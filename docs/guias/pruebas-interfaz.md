# Guía de pruebas de la interfaz

Lista de lo que hay que revisar en la plataforma: qué debe dejar hacer, qué **no** debe dejar
hacer y qué ya se sabe que falta. Sirve para quien prueba sin conocer el código.

Estado al 2026-11-23. Cuando cambie una pantalla, se actualiza su sección.

## Antes de empezar

1. Arranca la plataforma con `bash infra/local/start.sh` (guía en el
   [README](../../README.md#probar-la-plataforma-en-local)) y abre http://localhost:5173.
2. Usa estos usuarios ficticios. Prueba cada pantalla **con los dos**:

   | Usuario | Contraseña | Rol |
   |---|---|---|
   | `admin@example.test` | `clave-de-prueba-123` | Administrador: ve todo, incluido **Sistema** |
   | `agricultor@example.test` | `clave-de-prueba-123` | Agricultor: solo ve `finca-uts`, sin **Sistema** |

3. Datos de prueba que vas a ver: la finca **Finca de prueba** (Bucaramanga), el **Lote 1**
   con el `nodo-01` y el **Lote 2** con el `nodo-02`. El simulador manda una lectura de cada
   nodo cada 10 s, así que los valores cambian solos.
4. Ten abierta la consola del navegador (**F12 → Console**). Un texto en rojo es un error
   aunque la pantalla se vea bien: anótalo.

### Leyenda

| Marca | Significa |
|---|---|
| ✅ | Debe funcionar. Si falla, es un error para reportar |
| ⛔ | La plataforma **no** debe dejarlo hacer. Si lo deja, es un error grave |
| ⚠️ | Funciona a medias y ya se sabe. Revisa que el resto de la pantalla sirva |

## Cómo reportar un hallazgo

Un hallazgo por reporte, con esto:

```
Título:       Qué falla, en pocas palabras (ej.: «Histórico: con fechas al revés queda en blanco»)
Caso:         El código de esta guía (ej.: H-05), si aplica
Usuario:      admin o agricultor
Pantalla:     La dirección (ej.: http://localhost:5173/historico)
Pasos:        1. … 2. … 3. …
Esperado:     Lo que dice esta guía
Obtenido:     Lo que pasó
Evidencia:    Captura de pantalla; si hay error en la consola (F12), cópialo
Equipo:       Navegador, tamaño (escritorio o celular de 390 px) y modo (claro u oscuro)
Gravedad:     Bloqueante (no deja seguir) · Alta (un dato mal o un ⛔ que deja) ·
              Media (funciona con dificultad) · Baja (texto, color, alineación)
```

Si el error viene de un servicio, adjunta su log de la carpeta `.dev-logs/` (`api.log` para
casi todo, `web.log` si la página no carga).

## 1. Ingreso y sesión — `/login`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| A-01 ✅ | Entrar con el admin | Llega a **Finca** (`/`) con la finca y los dos nodos |
| A-02 ✅ | Entrar con el agricultor | Igual que A-01, sin la opción **Sistema** en el menú |
| A-03 ✅ | Contraseña incorrecta | «Correo o contraseña incorrectos». No dice cuál de los dos falló |
| A-04 ✅ | Correo que no existe | El mismo mensaje de A-03: no revela si el correo está registrado |
| A-05 ✅ | Correo sin `@`, o campos vacíos | No envía; marca el campo que falta o está mal |
| A-06 ✅ | Pulsar el ojo del campo contraseña | Muestra y vuelve a ocultar lo escrito |
| A-07 ✅ | Pulsar **Ingresar** y mirar el botón | Mientras espera dice «Ingresando…» y no deja pulsar dos veces |
| A-08 ⛔ | Fallar 10 veces seguidas con el mismo correo y luego poner la contraseña **correcta** | Sigue sin dejar entrar: el correo queda bloqueado 15 min. **Revisa el mensaje:** hoy dice «Espere un minuto», pero el bloqueo es de 15 min; repórtalo como texto engañoso. Para desbloquear antes, reinicia el script |
| A-09 ✅ | Ya dentro, recargar la página (F5) | Sigue con la sesión abierta |
| A-10 ✅ | Cerrar sesión (menú del usuario) | Vuelve al inicio de sesión |
| A-11 ⛔ | Tras cerrar sesión, pulsar **Atrás** en el navegador | No muestra datos de la finca: pide ingresar |
| A-12 ⛔ | Sin sesión, escribir a mano `http://localhost:5173/historico` | Manda al inicio de sesión |
| A-13 ⛔ | Copiar la dirección de una pantalla y abrirla en una ventana de incógnito | Pide ingresar |
| A-14 ✅ | Abrir **Términos** y **Política de datos** desde el inicio de sesión | Se leen sin haber ingresado |
| A-15 | Sin sesión, abrir `/riego` y entrar | Después de entrar queda en `/riego`, no en el panel |
| A-16 | El admin crea un usuario en **Sistema › Usuarios** con una contraseña temporal; entrar con ella | Lleva a «Cree su contraseña» y no deja abrir otra pantalla. Con la temporal mal dice «La contraseña actual no coincide»; con la nueva repetida distinta, «Las dos contraseñas nuevas no coinciden». Al guardar vuelve a donde iba y la próxima vez entra con la nueva |

## 2. Permisos: lo que el agricultor no puede hacer

Entra con el **agricultor** para todos estos casos.

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| P-01 ⛔ | Buscar **Sistema** en el menú (escritorio y celular) | No aparece |
| P-02 ⛔ | Escribir a mano `http://localhost:5173/sistema/usuarios` | «Esta sección es solo para el administrador del sistema.» No muestra la lista de usuarios |
| P-03 ⛔ | Lo mismo con `/sistema/fincas`, `/sistema/levantamiento`, `/sistema/sensores` y `/sistema/servicio-climatico` | El mismo mensaje de P-02 |
| P-04 ✅ | Revisar qué fincas ve | Solo **Finca de prueba** |
| P-05 ✅ | Entrar con el admin y repetir P-01 a P-03 | El admin sí ve y abre **Sistema** |

## 3. Finca (centro de control) — `/`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| C-01 ✅ | Mirar el croquis 3D | Se ven la finca, los dos lotes con sus árboles y los dos nodos con su etiqueta y humedad del suelo |
| C-02 ✅ | Cambiar entre **2D** y **3D**; usar **+**, **−** y pantalla completa | Cambia la vista sin errores; la pantalla completa se sale con Esc |
| C-03 ✅ | Arrastrar y girar el croquis 3D | Se mueve con suavidad y no se sale del terreno |
| C-04 ✅ | Pulsar un nodo en el croquis | Se resalta y muestra su ficha |
| C-05 ✅ | Esperar 30 s sin tocar nada | Los valores de humedad cambian solos y el indicador dice **En vivo** |
| C-06 ✅ | Revisar el **Resumen** | Finca, municipio, «Nodos en línea 2 de 2», riego y alertas coinciden con lo que se ve |
| C-07 ✅ | Revisar **Modelo de riego** | Una línea por nodo («Sin riego recomendado» o «Riego recomendado») |
| C-08 ✅ | Pestañas **Capas** y **Clima** | Capas prende y apaga lo que dice; Clima muestra lluvia, probabilidad, fuente (Open-Meteo) y hora |
| C-09 ✅ | Línea de tiempo: reproducir, cambiar velocidad (1 h/s) y ventana (24 h) | Las gráficas y el croquis siguen el tiempo; **En vivo** vuelve al presente |
| C-10 ✅ | Gráficas de abajo (suelo, temperatura, agua aplicada) | Una línea por nodo, con unidad (%, °C, L) y leyenda |
| C-12 | Mirar el mapa en una hora con lluvia y en una seca (reproducir la línea de tiempo) | Con lluvia caen gotas, el cielo se pone gris y la leyenda dice los mm de esa hora; con el suelo seco se ven grietas y polvo junto al nodo. La capa **Lluvia y suelo seco** lo apaga |
| C-11 ✅ | Texto del clima | Los mm son la lluvia que **llovió en las últimas 24 h**, no la prevista; anota cualquier texto que no cuadre |

## 4. Nodos — `/nodos`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| F-01 ✅ | Revisar la cabecera | Nombre, municipio y coordenadas de la finca |
| F-02 ✅ | Revisar cada nodo | Lote, estado (en línea o desconectado), última conexión, señal en dBm, firmware y los dos sensores de suelo (S1 y S2) |
| F-03 ✅ | **Ver mapa** de un nodo | Abre un mapa en el punto del nodo, cerca de Bucaramanga (no en el mar ni en 0,0) |
| F-04 ✅ | Tocar un nodo en el croquis 2D | Resalta su ficha |
| F-05 ✅ | **Registrar pH** | Abre **Registro de pH** (`/nodos/ph`, caso X-05) |

## 5. Histórico — `/historico`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| H-01 ✅ | Elegir cada nodo y cada variable (Suelo, Temperatura, Humedad del aire, Luz) | Una gráfica por variable, con su nombre y unidad en el título |
| H-02 ✅ | Periodo **En vivo** | Lecturas recientes que avanzan solas |
| H-03 ✅ | Periodos **24 h**, **7 días** y **30 días** | Promedio con su banda de mínimo y máximo, y el resumen debajo |
| H-04 ✅ | Luz | Se muestra como «Iluminado» u «Oscuro», nunca como número (de día, 6 a 18 h, iluminado) |
| H-05 ⛔ | Fechas con **Desde** posterior a **Hasta** | Avisa que el rango no es válido; no se queda en blanco ni muestra datos |
| H-06 ✅ | Fechas de hace un año | «Sin datos en el rango», no una gráfica vacía sin explicación |
| H-07 ✅ | Variables que ofrece | Suelo, temperatura, humedad del aire y luz. El pH no está: su historial se ve en **Registro de pH** (X-05) |
| H-08 ✅ | **Descargar CSV** con un nodo y un periodo | Baja un CSV hora por hora del primer nodo elegido; con **En vivo**, las últimas 24 h. Se abre en una hoja de cálculo |

## 6. Análisis — `/analisis`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| N-01 ✅ | **Analizar ahora** | Aparece una ejecución nueva por nodo en línea, con la hora |
| N-02 ✅ | Revisar una recomendación sin modelo | Explica el motivo (por ejemplo, que no hay un modelo de riego registrado); no muestra una probabilidad inventada |
| N-03 ⛔ | Arrancar con `bash infra/local/start.sh --no-sim`, esperar a que los nodos salgan «sin conexión» y pulsar **Analizar ahora** | No analiza: avisa que no hay nodos en línea |
| N-04 ⚠️ | Historial de análisis y ficha del modelo | El historial carga. La ficha del modelo sale con un modelo registrado (`avonitor-register-model`), con sus métricas frente a la meta de 80 %; sin modelo muestra el error «No hay un modelo de riego vigente» y el resto de la pantalla sigue sirviendo |

## 7. Sistema (solo admin)

### Servicio climático — `/sistema/servicio-climatico`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| S-01 ✅ | Abrir la pantalla | Estado, porcentaje de consultas exitosas en 24 h, último dato válido y la lista de consultas |
| S-02 ✅ | **Probar conexión** | «El servicio respondió» y una consulta nueva arriba de la lista, con su tiempo en ms |
| S-03 ✅ | Desconectar el internet del equipo y **Probar conexión** | Avisa que falló. Al recargar, esa consulta aparece como error. Que la lista no se actualice sola ya se sabe |

### Usuarios — `/sistema/usuarios`

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| U-01 ✅ | Abrir la pantalla | Lista con el admin y el agricultor; la fila propia dice «(usted)» |
| U-02 ⛔ | Buscar **Eliminar** en la fila propia | No existe: nadie puede eliminar su propia cuenta |
| U-03 ✅ | Eliminar al agricultor | Pide confirmación en la misma fila; al confirmar desaparece. Reinicia el script para que vuelva a existir |
| U-04 ⛔ | Después de U-03, entrar con el agricultor | No deja entrar |
| U-05 | Crear un usuario con **Generar** para la contraseña temporal; pulsar el ojo para verla | Aparece en la lista con «Debe cambiar la contraseña» y el formulario queda vacío. Con esa contraseña se sigue A-16 |
| U-06 ⛔ | Escribir una contraseña temporal de menos de 8 caracteres | Avisa «Al menos 8 caracteres» y **Crear usuario** no se puede pulsar |
| U-07 ⛔ | Crear otro usuario con el mismo correo en MAYÚSCULAS | «No se pudo crear» con el motivo; la lista sigue igual |

## 8. Otras pantallas

Si una pantalla falla al cargar, debe mostrar un mensaje de error claro con **Reintentar**, el
menú debe seguir funcionando y la aplicación **no** debe quedar en blanco. Si queda en blanco, es
un error **bloqueante**.

Si la pantalla misma falla, debe decir «Esta pantalla tuvo un problema» con **Reintentar**,
y al abrir otra sección todo vuelve a la normalidad. Repórtalo igual, con lo que estabas
haciendo y lo que diga la consola del navegador (F12): ese aviso evita la página en blanco,
pero no arregla el error.

| Caso | Pantalla | Qué revisar |
|---|---|---|
| X-01 ⚠️ | **Riego** (`/riego`) | Funciona con el simulador: encender (la orden pasa de «pendiente» a «aceptada» y la válvula se abre), apagar y el historial. El modo automático riega solo en el análisis de cada 30 min si hay modelo y el suelo está bajo el disparo (con el simulador y sin modelo no riega). Revisa que un segundo encendido se rechace y que el agricultor cambie el modo automático pero no los parámetros |
| X-02 ⚠️ | **Alertas** (`/alertas`) | Con `--disconnect nodo-02:90` en el simulador, a los 90 s aparece «nodo-02 desconectado» en 10 s o menos; un riego sin respuesta avisa a los 2 min, y un nodo que deja de mandar datos (`--no-sim` después de haberlo corrido) avisa «sin datos» a los 10 min. Marca una como vista y luego resuelta; una resuelta no vuelve atrás. El simulador arranca con el suelo en 45 % y lo va secando, así que enseguida sale «Suelo seco en nodo-0X» (una por nodo, que no se repite al resolverla mientras siga seco; vuelve a salir si un riego lo recupera y se seca otra vez) |
| X-03 ✅ | **Reportes** (`/reportes`) | Generar un reporte de un periodo y abrirlo: cifras del periodo, comparación de los nodos por variable y una tabla por nodo. **Descargar CSV** baja su resumen; imprimir oculta la navegación |
| X-04 ✅ | **Sistema › Sensores** (`/sistema/sensores`, solo admin) | La salud de cada nodo y sensor, el kit de cada nodo y el catálogo de componentes |
| X-05 ✅ | **Registro de pH** (`/nodos/ph`) | Guardar un pH entre 0 y 14 para un nodo: aparece como el último de ese nodo y en el historial. Un valor fuera de rango no se guarda |
| X-06 ✅ | **Sistema › Fincas y nodos** (`/sistema/fincas`, solo admin) | Crear una finca, agregar, editar y borrar lotes, y agregar y editar nodos. Una finca nueva solo la ve un agricultor si se le asigna en **Usuarios** |
| X-07 ✅ | **Sistema › Levantamiento** (`/sistema/levantamiento`, solo admin) | Marcar con el GPS el lindero, los lotes, la fuente de agua, tuberías, válvulas, hileras, árboles y sitios de nodos; corregirlos en la lista y verlos en el plano y en el mapa 3D de **Finca**. El GPS solo funciona en `localhost` o con HTTPS: desde el celular por la IP del equipo (`http://`) debe decir «La ubicación solo funciona con HTTPS…», sin romperse |

## 9. Un nodo que se desconecta

1. Apaga el script con **Ctrl+C** y vuelve a arrancarlo con `bash infra/local/start.sh --no-sim`.
2. Espera unos 5 minutos.

| Caso | Dónde mirar | Qué debe pasar |
|---|---|---|
| D-01 ✅ | **Finca** y **Nodos** | Los nodos dicen «sin conexión» y muestran la hora de la última conexión |
| D-02 ⛔ | Valores de los nodos desconectados | Se ven las **últimas** lecturas atenuadas, nunca ceros ni vacíos que parezcan datos |
| D-03 ✅ | Resumen | «Nodos en línea 0 de 2» |

Al terminar, reinicia el script sin `--no-sim` para que vuelvan las lecturas.

## 10. Revisiones en todas las pantallas

Haz esta pasada en cada pantalla al menos una vez.

| Caso | Qué revisar | Qué debe pasar |
|---|---|---|
| G-01 ✅ | **Celular:** F12 → icono de celular (Ctrl+Shift+M) → ancho **390** | Nada se sale por los lados, no hay barra horizontal, los botones se pueden pulsar con el dedo y el menú se convierte en barra inferior |
| G-02 ✅ | **Modo oscuro y claro** (selector en el menú de la cuenta) | Todo se lee: sin texto oscuro sobre fondo oscuro, gráficas y croquis incluidos |
| G-03 ✅ | **Recargar** (F5) en cada pantalla | Vuelve a la misma pantalla, sin errores en la consola |
| G-04 ✅ | **Idioma y formatos** | Todo en español; decimales con coma (54,1 %); unidades (%, °C, mm, L); horas de Colombia |
| G-05 ✅ | **Teclado:** recorrer la pantalla solo con Tab y Enter | Se ve dónde está el foco y se llega a todos los botones |
| G-06 ✅ | **Internet lento:** F12 → Network → «Slow 4G» y recargar | Muestra que está cargando; no aparecen ceros ni pantallas vacías mientras llegan los datos |
| G-07 ✅ | **Consola** (F12 → Console) | Sin textos en rojo |
| G-08 ✅ | **Direcciones que no existen** (ej.: `/no-existe`) | «Esta página no existe.» con **Ir a la finca** |

## 11. Para quien quiera ir más allá: la API

En http://localhost:8000/docs (Swagger) se puede probar la API directamente: **Try it out**
en `POST /api/v1/auth/login`, copiar el `access_token` y pegarlo en **Authorize**.

| Caso | Qué hacer | Qué debe pasar |
|---|---|---|
| Z-01 ⛔ | Con el token del **agricultor**, `GET /api/v1/users` | 403: no es admin |
| Z-02 ⛔ | Sin token (botón **Logout** en Authorize), `GET /api/v1/farms` | 401 |
| Z-03 ⛔ | `GET /api/v1/telemetry/recent` con `node_id=nodo-99` | 404, igual que si fuera de otra finca: no revela si existe |
| Z-04 ⛔ | `POST /api/v1/auth/login` con una contraseña de más de 128 caracteres | 422 que **no** repite la contraseña enviada |
