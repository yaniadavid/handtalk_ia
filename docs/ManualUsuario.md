# HandTalk AI - Manual de Usuario

## 1. Introducción

HandTalk AI es una aplicación que permite reconocer señas manuales mediante la cámara del dispositivo. El sistema procesa la imagen en tiempo real, identifica la seña realizada, muestra la palabra detectada junto con su nivel de confianza y permite enviar el mensaje reconocido por medio de un bot de Telegram.

Este manual explica paso a paso cómo utilizar las principales funciones de la página desde la perspectiva del usuario final.

## 2. Requisitos para utilizar la aplicación

Antes de iniciar, verifique que cuenta con lo siguiente:

- Una computadora con cámara web funcional.
- Acceso al navegador web donde se ejecuta la aplicación.
- Permisos habilitados para usar la cámara desde el navegador.
- Conexión a internet si se desea utilizar el envío de mensajes por Telegram.

## 3. Acceso a la aplicación

1. Si el navegador solicita permisos para utilizar la cámara, presione la opción **Permitir**.

## 4. Pantalla principal

Al ingresar a la aplicación, podrá visualizar la pantalla principal del sistema. Esta sección permite utilizar la cámara para detectar señas y mostrar el resultado de la predicción.
![alt text](Principal.png)

## 5. Uso del reconocimiento de señas

### 5.1 Iniciar la cámara

1. Ingrese a la pantalla principal de la aplicación.
2. Presione el botón **Iniciar cámara** o **Iniciar captura**.
3. Espere a que se active la cámara web.
4. Verifique que la imagen de la cámara se muestre en pantalla.
5. Coloque su mano frente a la cámara en una posición visible.

![IniciarCamara](IniciarCam.png)
![ManoEnCam](ManoCam.png)

### 5.2 Realizar una seña

1. Ubíquese frente a la cámara con buena iluminación.
2. Realice una de las señas disponibles en el sistema.
3. Mantenga la mano estable durante unos segundos.
4. Espere a que el sistema procese la imagen.
5. Observe la palabra detectada en el área de resultados.

Después de realizar una seña, la aplicación mostrará:

- La palabra detectada.
- El nivel de confianza de la predicción.
- Un mensaje de estado si la predicción fue aceptada o rechazada.

Si el nivel de confianza es alto, la predicción puede considerarse válida. Si el nivel de confianza es bajo, se recomienda repetir la seña con mejor iluminación y con la mano más centrada frente a la cámara.

![alt text](Si.png)

### 5.4 Detener la cámara

1. Presione el botón **Detener cámara**.
2. Espere a que la vista de cámara se desactive.
3. Verifique que el sistema deje de procesar imágenes.
   ![alt text](CamDetenida.png)

## 6. Envío de mensajes a Telegram

La aplicación permite enviar el mensaje detectado a través de un bot de Telegram, siempre que esta función se encuentre activada y configurada correctamente.

### 6.1 Enviar una predicción a Telegram

1. Realice una seña frente a la cámara.
2. Espere a que el sistema muestre la palabra detectada y presione la tecla **ESPACIO**.
3. Revise que la predicción sea correcta.
4. Presione el botón **Enviar a Telegram**.
5. Espere la confirmación del sistema.
6. Verifique en Telegram que el mensaje haya sido recibido correctamente.
   ![alt text](MandarTel.png)
   ![alt text](SeñalTelegram.png)

# Configuración

Permite modificar ciertos parámetros del sistema.

## 1. Configuración del umbral de confianza

El umbral de confianza define el porcentaje mínimo necesario para aceptar una predicción como válida.

### 1.1 Modificar el umbral

1. Dirijase al módulo Configuración
2. Busque la opción **Umbral de confianza**.
3. Desplace la barra hasta obtener el valor deseado.
4. Guarde los cambios.
5. Realice una nueva predicción para comprobar el comportamiento del sistema.
   ![alt text](umbral.png)

## 2. Visualización de señas disponibles

La aplicación puede mostrar una lista de las señas que el modelo es capaz de reconocer.

### 2.1 Consultar las señas

1. Ingrese a la sección de señas disponibles.
2. Revise el listado de palabras o clases registradas en el sistema.
3. Utilice únicamente las señas que aparecen en la lista.
   ![alt text](senasDisponibles.png)

## 3. Configuración del formato del mensaje de Telegram

El sistema puede permitir modificar el formato del mensaje que será enviado a Telegram.

### 3.1 Modificar el formato

1. Ingrese al área de Configuración.
2. Busque la opción **Formato del mensaje**.
3. Escriba el formato deseado para el mensaje.
4. Incluya la palabra detectada dentro del mensaje con el formato {palabra}.
5. Guarde los cambios.
6. Realice una predicción desde la pantalla principal.
7. Envíe el mensaje a Telegram para validar el nuevo formato.

![alt text](FormatoMsg.png)

![alt text](image-1.png)

### 3.2 Ejemplo de formato

```text
Mensaje detectado por HandTalk AI: {palabra}
```

En este ejemplo, `{palabra}` representa la palabra o texto reconocido por el sistema.

## 4. Activar o desactivar el envío a Telegram

El administrador puede habilitar o deshabilitar el envío de mensajes al bot de Telegram.

### 4.1 Activar Telegram

1. Ingrese al área de configuración.
2. Busque la opción **Envío a Telegram**.
3. Seleccione la opción **Activado**.
4. Guarde los cambios.
5. Regrese a la pantalla principal.
6. Realice una predicción y pruebe el botón de envío.

### 4.2 Desactivar Telegram

1. Ingrese al módulo administrativo.
2. Busque la opción **Envío a Telegram**.
3. Seleccione la opción **Desactivado**.
4. Guarde los cambios.ds
5. Regrese a la pantalla principal.
6. Verifique que el sistema no permita enviar mensajes a Telegram.

![alt text](TelegramApagado.png)
![alt text](EnviarApagado.png)

Esta función es útil cuando se desea probar el reconocimiento de señas sin enviar mensajes externos.

## 5. Historial de mensajes enviados

### 5.1 Consultar historial

1. Ingrese a la sección **Historial**.
2. Revise la lista de mensajes enviados.
3. Verifique la fecha, hora, palabra detectada y estado del envío.
4. Utilice esta información para validar el funcionamiento del sistema.

![alt text](Historial.png)

## Gestión de Señas

La pantalla **Gestión de Señas** permite administrar las señas registradas en el sistema HandTalk AI.

### 1. Ingresar a la sección Gestión de Señas

1. Abrir la aplicación **HandTalk AI**.
2. Dirigirse a la sección **Gestión de Señas**.
3. Verificar que se muestre el listado de señas disponibles.

### 2. Consultar las señas disponibles

1. Ubicarse en la tabla **Señas del modelo**.
2. Revisar la columna **Nombre** para conocer las señas registradas.
3. Revisar la columna **Muestras** para verificar cuántas muestras tiene cada seña.
4. Revisar la columna **Fuente** para identificar si la seña pertenece al modelo original.
5. Revisar la columna **Acciones** para conocer las operaciones disponibles sobre cada seña.

![alt text](GesitonSenas.png)

### 3. Agregar una nueva seña

1. Presionar el botón **+ Nueva seña**, ubicado en la parte superior derecha.
2. Completar los datos solicitados por el sistema.
3. Ingresar el nombre de la nueva seña.
4. Agregar una descripción.
5. Registrar o cargar las muestras necesarias para la nueva seña.
6. Guardar la información.
7. Verificar que la nueva seña aparezca en la tabla **Señas del modelo**.

![alt text](NuevaSena.png)
![alt text](ILoveU.png)

### 4. Editar una seña existente

1. Buscar en la tabla la seña que se desea modificar.
2. Dirigirse a la columna **Acciones**.
3. Presionar el botón **Editar**.
4. Modificar los datos necesarios de la seña.
5. Guardar los cambios realizados.
6. Confirmar que la información actualizada se muestre correctamente en la tabla.

![EditA](EditA.png)
![EditA](AActualizado.png)

### 5. Eliminar una seña

1. Buscar en la tabla la seña que se desea eliminar.
2. Dirigirse a la columna **Acciones**.
3. Presionar el botón **Eliminar**.
4. Confirmar la eliminación si el sistema muestra un mensaje de confirmación.
5. Verificar que la seña eliminada ya no aparezca en la tabla.

![alt text](EliminarILoveU.png)

Se recomienda eliminar una seña únicamente cuando ya no sea necesaria dentro del sistema, ya que podría dejar de estar disponible para el reconocimiento.

### 6. Restaurar el modelo original

1. Presionar el botón **Restaurar modelo original**, ubicado en la parte superior derecha.
2. Confirmar la acción si el sistema lo solicita.
3. Esperar a que el sistema restaure las señas originales.
4. Verificar que la tabla vuelva a mostrar las señas base del modelo.
5. Confirmar que el contador de señas activas se haya actualizado correctamente.

![alt text](RestaurarModelo.png)

Esta función permite recuperar la configuración inicial del modelo cuando se han realizado cambios en las señas registradas.

## 13. Recomendaciones para mejorar el reconocimiento

Para obtener mejores resultados al utilizar la aplicación, se recomienda:

- Usar la aplicación en un lugar con buena iluminación.
- Evitar fondos demasiado cargados o con muchos objetos en movimiento.
- Colocar la mano completa dentro del área visible de la cámara.
- Mantener la mano estable durante la predicción.
- Evitar movimientos bruscos mientras el sistema procesa la seña.
- Usar únicamente las señas disponibles en el sistema.
- Repetir la seña si el nivel de confianza es bajo.

## 14. Problemas frecuentes

### 14.1 La cámara no se activa

Posibles causas:

- El navegador no tiene permisos para usar la cámara.
- Otra aplicación está utilizando la cámara.
- La cámara no está conectada correctamente.

Solución recomendada:

1. Revise los permisos del navegador.
2. Cierre otras aplicaciones que usen la cámara.
3. Recargue la página.
4. Intente iniciar la cámara nuevamente.

### 14.2 El sistema no detecta la mano

Posibles causas:

- Mala iluminación.
- La mano está fuera del cuadro de la cámara.
- La seña se realiza demasiado rápido.
- El fondo dificulta la detección.

Solución recomendada:

1. Mejore la iluminación del lugar.
2. Coloque la mano al centro de la cámara.
3. Realice la seña de forma clara.
4. Mantenga la mano estable durante unos segundos.

### 14.3 La predicción es incorrecta

Posibles causas:

- La seña no pertenece a las clases entrenadas.
- El gesto se realizó de forma diferente al dataset utilizado.
- El nivel de confianza fue bajo.

Solución recomendada:

1. Consulte la lista de señas disponibles.
2. Repita la seña de forma más clara.
3. Verifique el nivel de confianza.
4. Ajuste el umbral desde el módulo administrativo si es necesario.

### 14.4 El mensaje no se envía a Telegram

Posibles causas:

- El envío a Telegram está desactivado.
- No hay conexión a internet.
- El bot de Telegram no está configurado correctamente.
- No existe una predicción válida para enviar.

Solución recomendada:

1. Verifique que Telegram esté activado en el módulo administrativo.
2. Revise la conexión a internet.
3. Realice una nueva predicción válida.
4. Intente enviar el mensaje nuevamente.

## 15. Flujo general de uso

El flujo recomendado para utilizar la aplicación es el siguiente:

1. Abrir la aplicación en el navegador.
2. Permitir el uso de la cámara.
3. Iniciar la captura de video.
4. Realizar una seña frente a la cámara.
5. Revisar la palabra detectada y el nivel de confianza.
6. Enviar el mensaje a Telegram si la predicción es correcta.
7. Consultar el historial si se desea validar el envío.
8. Detener la cámara al finalizar.
