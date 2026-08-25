# Aviso de rebote (ex "Bounce to Chatter")

## 1. Introduccion

### Comportamiento nativo de Odoo

Cuando un email enviado desde Odoo (factura, presupuesto, etc.) rebota, Odoo **si registra el bounce** pero de forma poco visible:

1. Incrementa un contador `message_bounce` en el contacto
2. Marca la notificacion del mensaje original como `bounce` (icono de sobre en el chatter)
3. Guarda el motivo del error en `failure_reason`

Para ver esta informacion, el usuario tiene que hacer click en el **icono del sobre** que aparece junto al mensaje original en el chatter. Ahi dice "Rebotado" con el detalle del error.

### Por que Odoo no lo muestra de forma mas visible

Los desarrolladores de Odoo diseñaron el bounce como **metadata del mensaje original**, no como un evento separado. La logica es:

- **El bounce es un estado del envio, no un mensaje nuevo.** Por eso lo guardan en `mail.notification`, vinculado al mensaje exacto y al destinatario exacto.
- **Evitar ruido.** En un envio masivo con 500 emails y 80 rebotes, serian 80 notas nuevas en el chatter. Con el enfoque de notificacion, solo ves un icono rojo en el mensaje original.
- **Modelo de datos limpio.** El bounce queda estructurado (que mensaje, que destinatario, que error) en vez de ser texto libre.

La decision tecnica es correcta, pero el resultado practico es que **nadie lo ve**. Ningun usuario hace click en el icono del sobre para verificar el estado de envio de cada mensaje.

### Que resuelve este modulo

Agrega un **banner de advertencia amarillo** directamente en el chatter del documento original cada vez que un email rebota. Es imposible no verlo — aparece como un recuadro destacado con el mensaje:

> ⚠ **Email no entregado**
> El correo enviado a **cliente@ejemplo.com** reboto. Verifique la direccion de email del contacto y reenvie el documento.

No reemplaza la informacion nativa de Odoo (que sigue disponible en el icono del sobre). La complementa haciendola visible.

---

## 2. Funcionamiento para el usuario final

### Flujo paso a paso

1. El usuario envia una factura por email desde Odoo (boton "Enviar e Imprimir")
2. El servidor de correo del destinatario rechaza el mensaje (bounce)
3. Odoo recibe la notificacion de bounce
4. El modulo detecta el bounce y **postea un banner de advertencia** en el chatter de la factura:

   > ⚠ **Email no entregado**
   > El correo enviado a **cliente@ejemplo.com** reboto. Verifique la direccion de email del contacto y reenvie el documento.

5. El usuario ve el banner amarillo en el chatter y puede tomar accion (corregir el email del contacto, reenviar)

### Donde aparece

En el chatter de **cualquier documento** que use `mail.thread`: facturas, presupuestos, pedidos de venta, pedidos de compra, tickets de helpdesk, etc.

### Como se ve

El mensaje aparece como un **recuadro amarillo** (Bootstrap `alert-warning`) dentro del chatter. Se distingue visualmente de las notas normales y los mensajes de seguimiento, haciendolo imposible de ignorar.

### Que tipo de mensaje es

Nota interna (`mt_note`). No genera notificaciones por email a seguidores — solo queda visible en el chatter del documento.

---

## 3. Parametrizacion

**Este modulo no tiene configuracion propia.** Funciona inmediatamente despues de instalarlo.

Sin embargo, para que los bounces lleguen a Odoo (prerequisito de infraestructura), se necesita que el correo este correctamente configurado. A continuacion se explica como verificar o configurar segun el tipo de instalacion.

---

### 3.1 Odoo.sh (Enterprise)

Odoo.sh gestiona el correo automaticamente. Solo hay que verificar 2 parametros:

#### Paso 1: Verificar el Dominio de Alias

El dominio de alias le dice a Odoo que dominio usar para las direcciones internas (como `bounce@miempresa.com`).

| | |
|---|---|
| **Menu** | Ajustes → Tecnico → Correo electronico → Dominios de alias |
| **Que verificar** | Debe existir al menos un dominio (ej: `miempresa.com`) |
| **Si no existe** | Crearlo con el dominio de la empresa |

#### Paso 2: Verificar el Bounce Alias

El bounce alias es el nombre de la casilla donde llegan los rebotes. Por defecto es `bounce`, lo que genera la direccion `bounce@miempresa.com`.

| | |
|---|---|
| **Menu** | Ajustes → Tecnico → Parametros → Parametros del sistema |
| **Clave** | `mail.bounce.alias` |
| **Valor esperado** | `bounce` (valor por defecto) |
| **Si no existe** | Crear el parametro con clave `mail.bounce.alias` y valor `bounce` |

> **Resultado:** Con ambos configurados, cuando un email rebota, la notificacion llega a `bounce@miempresa.com` y Odoo la procesa automaticamente. El modulo detecta el bounce y postea el banner en el chatter.

---

### 3.2 Instalaciones on-premise

En servidores propios, ademas de los pasos 1 y 2 de la seccion anterior, se necesitan **2 configuraciones adicionales**: un servidor de correo entrante y un cron que lo revise periodicamente.

#### Paso 3: Configurar servidor de correo entrante (fetchmail)

Sin un servidor de correo entrante, Odoo no puede leer los emails de bounce que llegan a la casilla. Es el paso mas critico de la configuracion on-premise.

**3a. Activar servidores de correo personalizados:**

| | |
|---|---|
| **Menu** | Ajustes → Conversaciones |
| **Opcion** | Activar "Servidores de correo electronico personalizados" |
| **Accion** | Guardar |

**3b. Crear el servidor entrante:**

| | |
|---|---|
| **Menu** | Ajustes → Tecnico → Correo electronico → Servidores de correo de entrada |
| **Accion** | Click en "Nuevo" |

Completar con estos datos:

| Campo | Que poner | Gmail | Outlook |
|-------|-----------|-------|---------|
| Nombre | Nombre libre | `Correo entrante Gmail` | `Correo entrante Outlook` |
| Tipo de servidor | Siempre IMAP | `IMAP` | `IMAP` |
| Nombre del servidor | Host del proveedor | `imap.gmail.com` | `outlook.office365.com` |
| Puerto | Puerto SSL | `993` | `993` |
| SSL/TLS | Siempre activado | ✓ | ✓ |
| Nombre de usuario | Email de la cuenta | `ventas@miempresa.com` | `ventas@miempresa.com` |
| Contraseña | Contraseña de app | `xxxx xxxx xxxx xxxx` | `xxxx xxxx xxxx xxxx` |

**3c. Probar conexion:**

| | |
|---|---|
| **Accion** | Click en "Probar y confirmar" |
| **Resultado esperado** | Mensaje "Conexion exitosa" |
| **Si falla** | Verificar host, puerto, credenciales y que SSL este activo |

> **Importante — Mismo email que el SMTP:** El servidor entrante debe usar el **mismo email** que el servidor saliente (SMTP). Odoo usa ese email como `Return-Path` al enviar. Cuando un correo rebota, la notificacion de bounce vuelve a esa misma casilla. Si son emails diferentes, los bounces no llegan a donde Odoo los busca.

> **Contraseña de aplicacion:** Gmail y Outlook no aceptan la contraseña normal para IMAP. Hay que generar una "contraseña de aplicacion" desde la configuracion de seguridad de la cuenta del proveedor (requiere tener verificacion en 2 pasos activada).

#### Paso 4: Verificar el cron de fetchmail

El cron es la tarea programada que revisa la casilla de correo entrante periodicamente. Sin el, Odoo nunca lee los bounces.

| | |
|---|---|
| **Menu** | Ajustes → Tecnico → Automatizacion → Acciones planificadas |
| **Buscar** | "Obtener correo electronico" |
| **Verificar** | Activo = Si, Intervalo = 5 minutos |
| **Si no aparece** | Instalar o actualizar el modulo `fetchmail` |

---

### 3.3 Resumen: como fluye un bounce

```
1. Usuario envia factura por email (boton "Enviar e Imprimir")
                    ↓
2. Odoo envia el email con Return-Path: bounce@miempresa.com
                    ↓
3. Servidor destino rechaza (email invalido, buzon lleno, etc.)
                    ↓
4. Notificacion de bounce llega a bounce@miempresa.com
                    ↓
5. Odoo lee el bounce:
   - Odoo.sh → automatico
   - On-premise → cron fetchmail cada 5 min
                    ↓
6. _routing_handle_bounce() ejecuta:
   - Logica estandar de Odoo (marca notificacion, incrementa contador)
   - + Este modulo: postea banner amarillo en el chatter
                    ↓
7. Usuario ve el banner "Email no entregado" en la factura
```

### 3.4 Checklist rapido

| # | Verificacion | Odoo.sh | On-premise |
|---|-------------|---------|------------|
| 1 | Dominio de alias configurado | ✓ Requerido | ✓ Requerido |
| 2 | `mail.bounce.alias` = `bounce` | ✓ Requerido | ✓ Requerido |
| 3 | Servidor correo entrante (IMAP) | — No aplica | ✓ Requerido |
| 4 | Cron fetchmail activo | — No aplica | ✓ Requerido |
| 5 | Instalar modulo `bounce_chatter` | ✓ Requerido | ✓ Requerido |

---

## 4. Referencia tecnica

### Arquitectura

```
bounce_chatter/
├── __manifest__.py
├── __init__.py
└── models/
    ├── __init__.py
    └── mail_thread.py      ← unico archivo de logica
```

### Modelo heredado

| Modelo | Tipo | Herencia |
|--------|------|----------|
| `mail.thread` | `AbstractModel` | `_inherit` |

Al heredar de `mail.thread` (AbstractModel), el override aplica automaticamente a **todos los modelos** que usan chatter: `account.move`, `sale.order`, `purchase.order`, etc.

### Decisiones tecnicas

| Decision | Justificacion |
|----------|---------------|
| `super()` sin asignar | En Odoo 19, `_routing_handle_bounce` retorna `None`. Los datos del bounce se leen de `message_dict` |
| `message_dict.get()` con defaults | Aunque el super accede con `message_dict['key']` (key directa), usamos `.get()` como proteccion defensiva |
| `bounced_partner[:1].name` | `bounced_partner` puede ser multi-recordset (Odoo busca por `email_normalized` que puede matchear varios partners). Sin `[:1]` crashea con `Expected singleton` |
| `markupsafe.escape()` + `Markup()` | Los headers de email son input externo — se escapan para prevenir inyeccion HTML/XSS |
| `sudo()` en browse de registros | Los bounces se procesan desde el cron de fetchmail, que puede no tener permisos sobre todos los modelos |
| `message_type='notification'` + `subtype_xmlid='mail.mt_note'` | Nota interna: visible en chatter pero no genera emails a seguidores (evita loops) |
| `try/except KeyError` en `self.env[msg.model]` | Proteccion contra modelos desinstalados cuyo `mail.message` persiste en DB |
| `recipient_info` fuera del loop | El email/partner bounceado es el mismo para todos los mensajes del bounce — se calcula una vez |

### Dependencias

| Modulo | Motivo |
|--------|--------|
| `mail` | Provee `mail.thread`, `mail.message` y `_routing_handle_bounce` |

### Seguridad

No define permisos propios. Usa los permisos existentes de `mail.thread` y opera con `sudo()` solo para la lectura de registros durante el procesamiento del bounce (contexto de cron).

### Verificacion

**Prerequisitos:**
- Dominio de alias configurado en **Ajustes → Tecnico → Correo electronico → Dominios de alias**
- Parametro `mail.bounce.alias` con valor `bounce` en **Ajustes → Tecnico → Parametros → Parametros del sistema**
- En on-premise: servidor de correo entrante configurado y cron fetchmail activo

**Test funcional:**

1. Instalar el modulo
2. Enviar un email desde una factura a una direccion invalida (ej: `test@dominio-inexistente.xyz`)
3. Esperar a que Odoo procese el bounce (en Odoo.sh es automatico, en on-premise esperar al cron o ejecutar manualmente)
4. Verificar que aparece la nota "Email rebotado" en el chatter de la factura
5. Verificar en logs del servidor: `Bounce registrado en account.move,<id> para test@dominio-inexistente.xyz`

---

**Nota de origen:** este repositorio es una reconstrucción a partir del texto de `description` del manifest de la instancia instalada (`GuvensConsultora/bounce_chatter`, autor original **Guvens Consultora**), reproducido porque el repositorio original no era accesible para respaldo. No es una copia git del historial original.
