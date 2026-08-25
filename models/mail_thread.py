import logging

from markupsafe import escape, Markup

from odoo import api, models

_logger = logging.getLogger(__name__)


class MailThread(models.AbstractModel):
    _inherit = 'mail.thread'

    @api.model
    def _routing_handle_bounce(self, email_message, message_dict):
        """Override: registra el bounce en el chatter del documento original.

        # Por que: Odoo nativo solo incrementa el contador de bounce en el partner,
        # pero no deja rastro en el documento (factura, pedido, etc.).
        # Este override postea una nota interna en el chatter para que el usuario
        # sepa que el email no llego al destinatario.
        # Patron: herencia de AbstractModel — afecta a todos los modelos con mail.thread
        """
        # Ejecutar logica estandar (incrementa bounce en partner, actualiza notificaciones)
        # Por que: en Odoo 19 este metodo retorna None, los datos quedan en message_dict
        super()._routing_handle_bounce(email_message, message_dict)

        # Obtener datos del bounce desde message_dict (poblados por _message_parse_extract_bounce)
        bounced_email = message_dict.get('bounced_email', '')
        bounced_partner = message_dict.get('bounced_partner', self.env['res.partner'])
        bounced_message = message_dict.get('bounced_message', self.env['mail.message'])

        if not bounced_message:
            return

        # Construir info del destinatario una sola vez (es la misma para todos los msgs)
        # Por que: bounced_partner puede ser multi-recordset (search por email_normalized),
        # usar [:1] para evitar Expected singleton
        partner_name = bounced_partner[:1].name if bounced_partner else ''
        recipient_info = escape(bounced_email or partner_name or 'desconocido')

        for msg in bounced_message:
            if not msg.model or not msg.res_id:
                continue

            # Verificar que el modelo existe y tiene chatter
            try:
                record = self.env[msg.model].sudo().browse(msg.res_id).exists()
            except KeyError:
                _logger.warning("Bounce: modelo '%s' no encontrado", msg.model)
                continue

            if not record:
                continue

            # Postear nota interna con estilo banner de advertencia
            # Por que: Bootstrap alert-warning renderiza un recuadro amarillo visible
            # en el chatter, mucho mas notorio que texto plano
            body = Markup(
                '<div class="alert alert-warning" role="alert">'
                '<h4 class="alert-heading mb-1">&#9888; Email no entregado</h4>'
                'El correo enviado a <b>%s</b> reboto. '
                'Verifique la direccion de email del contacto y reenvie el documento.'
                '</div>'
            ) % recipient_info
            record.message_post(
                body=body,
                message_type='notification',
                subtype_xmlid='mail.mt_note',
            )
            _logger.info(
                "Bounce registrado en %s,%s para %s",
                msg.model, msg.res_id, recipient_info,
            )
