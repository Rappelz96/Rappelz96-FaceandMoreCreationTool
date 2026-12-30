# Rappelz96 FaceandMore CreationTool – Tutorial para principiantes

> Traducción hecha por el asistente, sin revisión de hablantes nativos. Versión de referencia: [TUTORIAL_en.md](TUTORIAL_en.md). Estado descrito: **0.69.0 (beta)**.

El programa crea caras para PES 2021 / Football Life (Windows) a partir de fotos.

> **Importante**: necesitas **tus propias carpetas de caras de PES** (caras y peinados). Los archivos del juego, `Player.bin` y las fotos no se incluyen. El programa **nunca toca la carpeta del juego**: las caras terminadas las copias tú. Haz antes una copia de seguridad.

## 1. Instalación
1. Descarga el paquete completo de Windows en **Releases** de GitHub y extrae **toda la carpeta** en un sitio con permiso de escritura (no en «Archivos de programa»).
2. Inicia `Rappelz96-FaceandMoreCreationTool.exe` o `Start_FaceForge.bat`. No hace falta instalar Python.
3. Para una beta nueva usa una **carpeta nueva**.

## 2. Primer inicio
Abre **Ajustes**; el asistente te guía: carpetas de caras, **carpeta de salida**, `Player.bin` (opcional), paquetes de caras (cuantas más, mejores sugerencias), rendimiento (CPU/GPU), idioma y tema (incl. **Cyber Blue**). La **página de inicio** muestra caras y proyectos recientes, últimas exportaciones y un diagnóstico.

## 3. Crear una cara desde una foto
1. Página **Fotos**: arrastra las fotos a la lista.
2. Escribe el **ID del jugador** (nombre de la carpeta) y el nombre.
3. Buena foto: de frente, luz uniforme, cara grande, boca cerrada. Fotos de perfil ayudan.
4. **Guías** sobre la foto: óvalo, línea de los ojos, eje central, tercios; se muestra la inclinación.
5. Pulsa **Crear** o **Crear todo**; se ven el progreso y el tiempo restante. Tras la primera cara terminada, el tiempo restante es más preciso; el programa recuerda la duración por cara.
6. Al final, la lista de **avisos** (boca abierta, peinado incierto…) indica qué aún no coincide con la foto.
Las caras quedan en la carpeta de salida (una carpeta por ID). **Cargar carpeta de salida …** las devuelve a la lista.

## 4. Retoque (editor)
Clic derecho en una cara → retoque. Controles de **color** y **forma**; **antes/después**; los valores son **siempre absolutos desde el original** (nada se acumula; todo a cero = original). **Perfiles** reutilizables; **Aplicar perfil a la selección …** (clic derecho, varias caras) con progreso, informe y **Deshacer**. Pincel de retoque, corrección automática de manchas, igualar el tono de piel. Revisa los **ojos** tras cambios de forma.

## 5. Ventana 3D
Botón izquierdo: girar; derecho: mover; rueda: zoom. Vistas (frente/izquierda/derecha/arriba) arriba a la derecha, barra de herramientas abajo. La casilla de comparación muestra el estado guardado. Partes separadas (cuero cabelludo, pelo, barba). **Ajustar pelo / barba**: correcciones pequeñas y limitadas (±5 mm, 95–105 %, ±5°). Pincel de escultura: **Guardar copia**; el original no se sobrescribe.

## 6. Los ojos
**Altura (X)**: positivo = **arriba**; **profundidad (Y)**: positivo = **hacia atrás** – *confirmados en el juego*. **Distancia (Z)**: en sentido contrario en cada ojo – *deducido de imágenes*. Un paso de 0,005 ya se nota; enlazar, espejo, promedio, deshacer/rehacer (Ctrl+Z / Ctrl+Y), diagnóstico y ventana de **vista 3D** con cinco vistas. Antes de guardar se hace copia de seguridad de `face.fpk`.

## 7. Estudio de texturas
Lista de texturas, tira de miniaturas, canales RGBA/RGB/R/G/B/A en bruto (sin interpretar), control antes/después, **exportar PNG** e **importar PNG en una copia** (solo del mismo tamaño; el original queda intacto). *Confirmado en el juego: una textura importada aparece.* Reescribir añade un ligero ruido de compresión.

## 8. Estudio de miniface
El miniface es la imagen pequeña del jugador (alineación, ficha). Elige una foto, ajusta zoom y desplazamiento y guarda `player_<ID>.dds` (256×256, DXT5); el anterior se guarda como `.backup`. *Formato, ruta y transparencia confirmados en el juego.* En un mod: `common\render\symbol\player\<ID>.dds`.

## 9. Assets, proyectos, equipos
**Assets**: explora caras y peinados (búsqueda, categorías, filtro de color, favoritos). **Proyectos**: guardado con versiones, archivos. **Asignar equipo …**: ID y nombre los escribes tú; al exportar puede crearse una carpeta por equipo.

## 10. Exportar
Carpeta o ZIP, con una disposición (A a D). Antes de cada exportación, la **comprobación** revisa caras dañadas, texturas ausentes, IDs duplicados o inválidos y destinos existentes: los **errores** detienen, los **avisos** preguntan; un destino sustituido se conserva como carpeta `.backup`. Después **tú** copias la carpeta al mod del juego, p. ej. `…\livecpk\<Mod>\Asset\model\character\face\real\<ID>`, y sales y vuelves a abrir la pantalla del jugador.

## 11. Actualizaciones
**Ajustes → Actualizaciones**: buscar, instalar desde la web o desde un ZIP; copia de seguridad antes de instalar y restauración posible. Es una beta: guarda copias de tus caras importantes.

## 12. Si algo falla
Cara ≠ foto: lee los avisos, mejor foto, corrige en el editor. Manchas: corrección automática/pincel. Peinado: elige otro en Assets. Ojos: pasos pequeños + vista 3D. Exportación detenida: resuelve la lista de la comprobación. Nada cambia en el juego: ¿carpeta de mod correcta? ¿ID correcto? Reabre la pantalla del jugador.

## 13. Qué está verificado en el juego (0.69.0, una cara)
**Confirmado**: ejes de ojos X e Y, importación de texturas, archivo de miniface. **Probado, no verificado en el juego**: el resto. **Aún no**: espejo de pelo.

## 14. Novedades de la versión 0.68

- **Cambio de pelo:** Pasa el pelo (y, si quieres, la barba) de otra cara a la tuya. El color del pelo se puede elegir, también libremente con el selector de color. «Antes / después» alterna la vista y los buenos ajustes se guardan como preajuste. Con «Llevar la barba del donante» desactivado, tampoco queda una barba completa.
- **Igualar la piel:** En el espacio de trabajo 3D está el botón «Igualar la piel …». Iguala el tono, el brillo y el color en cejas y párpados, muestra una vista previa en la cabeza 3D y escribe el resultado en una copia.
- **Ajuste automático de pelo / barba:** El botón «Ajustar automáticamente (1 clic)» coloca los controles por ti. Se deshace con Ctrl+Z.
- **Vista de comparación:** La foto y la cara se pueden superponer o poner lado a lado. También muestra, como antes / después, lo que ha cambiado una modificación en la cara.
- **Piel a partir de fotos:** El brillo y los tonos naranjas en cejas y párpados se atenúan al crear la cara y el color se ajusta al resto de la piel.
- **Estado de las pruebas:** Confirmado en el juego: brillo y color de la piel en cejas y párpados, cambio de pelo con y sin barba completa. Solo probado, no visto en el juego: Igualar la piel, ajuste automático, vista de comparación, preajustes del cambio de pelo.

## 15. Novedades de la versión 0.69

- **Ajuste en la vista de comparación:** un valor indica cuánto encaja la cabeza con la foto; aparte, la estructura ósea (pómulos, frente, barbilla, puente nasal), los tercios de la cara y la simetría.
- **Buscar una cabeza que encaje mejor:** primero el tono de piel más cercano, luego la forma. «Usar como cabeza base» la fija como base para caras nuevas.
- **Foto a cara:** se reconocen bigote y perilla, la piel recibe poros finos y las cejas pálidas se refuerzan. El color de barba de la foto solo vale para donantes con textura de barba propia.
- **Estado de la verificación:** visto en el juego: búsqueda de cabeza con tono de piel adecuado. Solo probado: poros, cejas, color de barba, nuevos puntos de medida.

## 16. Novedades de la versión 0.69.1

- **Vista 3D más nítida:** cuando dejas de girar, la imagen se vuelve a renderizar en segundo plano en dos etapas, más grande. En Ajustes → Rendimiento elige «Vista 3D»: Rápida, Equilibrada o Máxima calidad.
- **Tarjeta gráfica:** con el paquete `moderngl` la tarjeta gráfica ayuda a dibujar la imagen 3D; si no, se usa la CPU automáticamente. El modo «CPU» o «Ahorro de energía» desactiva la tarjeta gráfica.
- **Vista previa de peinados:** en la ventana 3D «Cambiar pelo» elige una categoría (Corto, Medio, Largo, Mucho volumen, Coleta/moño, Rapado, Sin pelo, Barba), mira las vistas previas y pon un peinado en tu cara. «Añadir carpeta de peinados …» llena las categorías.
- **Progreso y OK:** mientras se cargan las vistas previas y se calcula un peinado, una barra en la ventana y en la barra de estado de la página 3D muestra el progreso. «OK» escribe el peinado elegido en una copia y cierra la ventana; el original no cambia.
- **Equipo en el editor de caras:** en la tarjeta «Base» escribe el ID y el nombre del equipo y pulsa «Aceptar»: vale para las caras marcadas. En «Buscar jugador» el equipo está junto al ID; doble clic en la columna «Equipo» abre «Asignar equipo».
- **Comandos y ayuda en la ventana 3D:** el botón «Ayuda y comandos» está siempre visible. Escribe p. ej. «piel más cálida», «orejas más grandes», «boca más ancha», «ojos más juntos», «igualar piel» o «cambiar pelo». «Ajustar automáticamente» funciona con un clic, también sin selección.

## 17. New in version 0.70

- **Layer Studio:** use the ↶ and ↷ buttons (or Ctrl+Z / Ctrl+Y) to undo and redo; ▲ and ▼ change the layer order.
- **UV view:** the "UV" checkbox draws the head model's triangles over the texture, so you see where a tattoo or scar lands on the head. Below the list you see the texture's size, format and mip levels.
- **3D live:** "3D live" shows the layers on the 3D head at once. Closing the window or unticking it returns the preview to the saved face.
- **Check before writing:** "Apply" reports invisible, fully transparent or off-texture layers and writes only into a copy; the original stays unchanged. (Text in this chapter is English in languages that have no translation yet.)
- **Freeze mask in sculpting (❄):** with ❄ a click protects an area, Shift+click frees it, ❄✕ clears all. Protected areas (blue dashed) are not moved by any brush; X symmetry mirrors the mask.
- **Start Blender (Blender ▶):** next to the Blender export this button starts Blender. It uses the saved path or a standard install, otherwise you pick blender.exe once. It only starts the program; your face is not changed.
- **Script layer (Aa):** in the layer studio the “Aa” button turns a text (name, phrase) into a tattoo layer. Position, size, rotation and opacity work like for any PNG layer.
- **Skin from photo (face editor):** the “Skin from photo …” button rebuilds the skin of the opened face from a photo and writes it into a copy (new or empty folder). Head shape, hair and eyes stay, the original is not changed. Afterwards you see the skin distance to the photo before and after.
- **Ajustar el tono de piel a la foto** / **Suavizar las cejas** (activado por defecto): tras la creación, el tono de piel se mide con la foto y se ajusta, y las cejas demasiado oscuras se suavizan.
- **Suavizar la piel** / **Igualar ojeras** (desactivado por defecto): para fotos muy contrastadas; suaviza las manchas de la piel y las ojeras oscuras.
- **Barba, pelo, luz:** la cara solo recibe la barba completa del donante si la foto muestra una; el bigote y la perilla vienen de la foto. El pelo claro y largo ya no se oscurece. Al igualar la piel se conservan la luz y las sombras de la foto.
- **Elegir el mejor de 8 peinados (tarda más):** Con peinado automático la herramienta crea 8 variantes (unos 4 minutos por cara) y se queda con la mejor.
- **Comparar variantes** – en el editor de caras: muestra todas las variantes con notas sobre lo que difiere de la foto. «Usar esta» vuelve a crear la cara con ese peinado.

## 18. Novedades de la versión 0.71

- Automático: se eliminan los mechones pintados en la frente de la cabeza base. El rubio claro se mide en la parte clara del pelo.
- **Comprobar calidad** (Face Editor): muestra si los archivos están completos, qué difiere de la foto y qué puedes hacer. No confirma el aspecto en el juego.
- La ventana de variantes muestra primero tu foto para comparar.

## 19. Novedades de la versión 0.72

- Elección de peinado: se descartan los donantes con trenzas o mechones colgantes cuando tu foto no los muestra.

## 20. Novedades de la versión 0.73

- Con tarjeta gráfica la vista 3D es mucho más rápida y se mantiene nítida al girar. Sin ella funciona como antes.

## 21. Novedades de la versión 0.74

- Tras una actualización, una ventana muestra las novedades (en inglés); se abre de nuevo desde la ayuda (F1). Allí un botón copia los datos del sistema para informar errores.

## 22. Novedades de la versión 0.75

- En la página «Exportación» ya solo el botón «Instalar en el juego» instala en el juego: guarda lo reemplazado, permite deshacer y ofrece añadir la línea que falta en sider.ini.
- Se han quitado los botones repetidos: usa la barra lateral, la cabecera y F1.
- Las actualizaciones se buscan como máximo cada 12 horas; una versión nueva aparece como botón abajo a la derecha.
- En ventanas bajas el diseño es más compacto para tener que desplazarse menos.

## 23. Novedades de la versión 0.76

- La ventana de paquetes de caras muestra al instante la lista guardada y busca cambios mucho más rápido. «Buscar paquetes nuevos ahora» vuelve a comprobar cuando quieras.

## 24. Novedades de la versión 0.77

- Los ajustes incluyen ahora un «Perfil de rendimiento». La opción automática se adapta a tu PC; si cambias tú la vista 3D o la caché, tus valores se conservan. Las caras creadas son iguales con todos los perfiles.

## 25. Novedades de la versión 0.78

- En pantallas pequeñas o ampliadas, las ventanas y las herramientas 3D ya caben: los botones pasan a una segunda línea y las columnas altas se pueden desplazar.

## 26. Novedades de la versión 0.79

- Tras una acción, la barra de estado muestra si terminó o falló, con porcentaje donde hay algo que contar. La instalación en el juego tiene barra de progreso.

## 27. Novedades de la versión 0.80

- Los diálogos y las ventanas de herramientas se abren donde los dejaste; los redimensionables conservan también su tamaño.

## 28. Novedades de la versión 0.81

- «Face con 1 clic» (página de inicio y barra de fotos): eliges fotos y obtienes las caras terminadas. No se instala nada en el juego.
- Las fotos demasiado oscuras o con tono cálido y las sombras duras en un lado de la cara se compensan antes de leer los colores; tu archivo de foto no cambia.

## 29. Novedades de la versión 0.82

- El espacio 3D tiene la pestaña «Hair Studio»: elige un peinado de tu biblioteca de caras, ajusta color, posición y tamaño, guárdalo como plantilla y escríbelo con «Escribir en una copia». Sin tarjeta gráfica la cabeza gira ahora con mucha más fluidez.

## 30. Novedades de la versión 0.83

- Con la opción FLAME, una sonrisa o una boca abierta en la foto se eliminan en parte de la forma de la cabeza.

## 31. Novedades de la versión 0.84

- Los jugadores se reconocen mejor por el nombre del archivo. La columna de estado muestra los dudosos o ambiguos; con doble clic eliges el jugador y el programa lo recuerda. Con «Peinado propio del facepack» se usa el peinado de la cara de ese jugador si es utilizable. Puede ser más antiguo que tu foto.

## 32. Novedades de la versión 0.85

- Modo por lotes: las subcarpetas son equipos. Una vista previa muestra lo que se creará; puedes asignar equipos, excluir fotos y elegir jugadores. Las caras van a salida/equipo/ID; las existentes se omiten. 3D: la pestaña «Cámara» tiene controles y la lista de teclas.
- En la pestaña «Cámara»: gira la luz libremente (vista de material), muestra la foto en la esquina o superponla semitransparente sobre la cabeza en la vista «Frente».

## 33. Novedades de la versión 0.86

- La vista previa del lote muestra la comprobación de cada foto y al terminar aparece un informe (guardado también como texto). En la pestaña «Cámara» puedes elegir una foto lateral para una vista lateral y ajustarla con cuatro controles.

## 34. Novedades de la versión 0.87

- Carpetas de liga: liga/equipo/foto. En la vista previa puedes cambiar una foto y desde el informe volver a crear los fallidos. En 3D, «Antes | Después» muestra ambos estados y la foto lateral se arrastra con el ratón.

## 35. Novedades de la versión 0.87.1

- Los motivos de la comprobación de fotos aparecen en tu idioma. La lista de luces muestra «Luz propia», la foto elegida con «Otra foto» se recuerda con la cara y la lista de teclas distingue giro e inclinación.

## 36. Novedades de la versión 0.88

- **Tema:** Grafito (oscuro premium).
- **3D Workspace:** Vista grande (F), Acercar a la cara (G).
- **Herramientas de foto:** Reflejar, Enderezar, Recortar (arrastra un marco), Brillo, Contraste, Nitidez; Corregir ojos y boca. Se guarda una copia; el original no cambia.
- **Pausa:** En pausa. «Continuar» crea la cara siguiente.
- **Revisar minifaces:** Sin miniface; La misma imagen en varios jugadores.
- **Comparar caras:** Selecciona de dos a cuatro caras.
- **Recursos:** Clic derecho: favorito. Arrastra una miniatura a la vista previa o a «Face Editor» para usarla.

## 37. Novedades de la versión 0.89

- **Hair Studio:** Nuevas categorías de peinado: Crew Cut, French Crop, Textured Crop, Raya al medio, Raya al lado, Undercut, Fade, High Fade, Low Fade, Mullet, Slick Back, Rizado, Ondulado.
- Para asignar: haz clic en un peinado y elige en «Categoría propia». Las nuevas categorías están vacías hasta que asignes; una por peinado. También valen en el explorador de recursos y al cambiar el pelo.
- Corto, medio y largo se deciden ahora por la longitud del pelo; la barba no cuenta. Vuelve a leer la biblioteca una vez en el explorador de recursos.
- «Rapado» vuelve a encontrar peinados, también al crear desde fotos.
- **Biblioteca de peinados:** Categorías a la izquierda, peinados en una cabeza neutra, vista de frente o de atrás, tres tamaños. Un clic muestra el peinado en tu cara; solo se escribe en una copia.
- Cambio de pelo: algunas cabezas con pelo largo ya no conservan un parche en la nuca tras un peinado corto.
- Muchos peinados ya están preclasificados por estilo (sugerencia estimada a partir de imágenes). Tu elección siempre tiene prioridad.
- Las categorías vacías ya no se muestran.
- La comprobación de paquetes en segundo plano ya no vuelve a la página 1 si nada ha cambiado.
- La lectura de la biblioteca ahora también se ve en la barra inferior de la ventana principal.
- Dentro de una categoría de estilo, un «?» bajo la imagen indica que es solo una sugerencia.
- Editor de pelo en Hair Studio: filtra los peinados existentes por largo, textura, volumen, raya y lados.

## 38. Novedades de la versión 0.90

- **⚡ Face con 1 clic …** ◀
- **Face Editor:** Añadir fotos ▾ · Editar foto ▾
- **Ventana principal:** Automático (pantalla) ⛶
- **Foto al lado** → 3D Workspace
- **Arrugas / edad**, también como relieve (comprobar en el juego) → Igualar la piel
- **Cuentagotas: tono de una imagen …** → Igualar la piel
- **Reflejar peinado** → Biblioteca de peinados
- **Borrar vistas previas** → Rendimiento y hardware
- **Importar paquete de caras desde ZIP …**
- **Pegar imagen del portapapeles (Ctrl+V)**
- **Editar en Blender:** Blender se abre con la cara y el pelo. Modela y guarda con Ctrl+S. No añadas ni borres vértices.
- **Editar en Blender:** No se ha aplicado: la cara queda igual: Falta un objeto o se ha renombrado; Se han cambiado las caras o el orden de los vértices. La cara ha cambiado mientras tanto. Ábrela de nuevo en Blender.
- **+1:** Mismo peinado también en
- **No sirve como peinado:** Este filtro de Assets muestra esas caras; haz clic en una para ver el motivo.
- Algunas cabezas están construidas de forma distinta a las demás. Si el cuero cabelludo no encaja, el peinado no se ofrece; el filtro indica el motivo.
- **Vincular una biblioteca de peinados:** Los archivos se quedan donde están; no se copia nada.
- **Quitar la cinta del pelo:** Cuando el programa elige el peinado, lo invierte para que coincida con la foto y omite la cinta del pelo.
- **Solo bigote:** Al tomar la barba también puede tomar solo el bigote o solo la barba del mentón y las mejillas (solo en barbas con piezas 3D propias).
- **Ajustes guardados (incluida):** Las plantillas incluidas solo contienen números, ningún peinado. Si falta el original, se elige el más parecido de tus carpetas, o ninguno si nada encaja. La primera búsqueda puede tardar unos minutos.
- Las partes de los ojos del modelo de pelo se omiten al cambiar. La cara conserva sus propios ojos.
- **Antes y después juntos:** En la biblioteca de peinados, las flechas recorren los peinados.
- **Guardado sin pérdidas:** Al guardar una textura solo se recalculan los bloques de 4×4 modificados; el resto no cambia.
- Antes de guardar una textura, el programa muestra formato, resolución, tamaño del archivo y porcentaje del área modificada.
- En el Estudio de texturas, las líneas UV muestran dónde están los modelos sobre la textura y cuántos triángulos quedan fuera.
- El Estudio de capas recuerda las capas por cara y textura y las vuelve a mostrar la próxima vez; el facepack no cambia.
- **Visualización nítida:** Se aplica desde el próximo inicio. Con escala de Windows al 125 o 150 % el texto se ve nítido; las imágenes parecen proporcionalmente más pequeñas.
- Si hay varias tareas a la vez, el pie muestra cada una; hay botón de parada al crear caras.
- **Apagar al terminar:** casilla junto al botón de detener. Tras la creación el PC se apaga después de 60 segundos de cuenta atrás; «No apagar» lo cancela. Si detienes, sigue encendido. La casilla está desactivada en cada inicio.
- Modo lote → **Equipo completo**
- **Varias carpetas:** Tras la primera carpeta, «Equipo completo» pregunta si desea añadir otra. Con varias carpetas, una carpeta sin subcarpetas es un equipo propio con el nombre de la carpeta.
- **Varias caras a la vez:** Al crear varias caras se hacen hasta 4 al mismo tiempo, si la memoria y el procesador lo permiten. No con «la mejor de 8», ahorro de energía ni en proyectos.
- **Carpeta del club:** Una cara con equipo (introducir ID/nombre del equipo, «Usar») se crea en `salida\<nombre>`; si no, directamente en la salida. Las ya creadas no se mueven.
- **Imágenes del equipo:** Tras «Equipo completo», la carpeta del equipo tiene `Screenshots` con una imagen por jugador y `squad_overview.png` con todos (requiere renderizar el resultado).
- **Elección del peinado:** Los protectores de cabeza y las cintas ya no se eligen automáticamente; las rastas y trenzas solo si nada más encaja o la propia cabeza del jugador las tiene. En la ventana de peinados puedes elegir cualquiera.
- **Ojos:** Al adaptar la cabeza a la foto, ambos ojos quedan a la misma distancia del centro, a la misma altura y profundidad, para que el jugador no bizquee en el juego. Vuelve a crear las caras anteriores.
- **Informe de calidad:** En «Exportar», «Informe de calidad» revisa las caras seleccionadas (si no, todas): archivos, texturas, minicaras, diferencias con la foto, equipos y destino. Solo cambia lo que tú pulses.
- **¿Qué debe quedar en la carpeta del equipo?** Al iniciar «Equipo completo» eliges qué queda en la carpeta además de las carpetas de jugadores y «Screenshots». Solo se borra tras crear todo con éxito.
- El «Informe de calidad» también revisa mallas y ojos, marca ojos y pelo en 3D y corrige los ojos con copia. Antes de exportar se muestran de nuevo los errores.
- Barba de otro donante (ID, vacío = ninguna) („Elegir barba por imagen“) Bigote · Perilla · Barba completa: „Buscar en todo“. „Según la foto“. Barba completa / Solo bigote / Solo mentón y mejillas.
- Coincidencia con la foto: 0–100 de 100.
- Mejorar automáticamente (varios min).
- **Resumen de plantilla:** Haz clic en una cara para abrir el editor. Primero lo que necesita trabajo.
- **Buscar huecos:** Lista CSV con nombre o ID, equipo y, si quieres, valoración. Sin ID se busca el nombre en Player.bin. Doble clic abre la búsqueda de imágenes.
- **Crear pack de caras:** El ZIP contiene los archivos del juego, minicaras, una imagen, la lista de jugadores e instrucciones en alemán e inglés. No incluye fotos.
- **Adoptar equipos**
- **Más fotos:** De dos a cuatro fotos de frente mejoran la forma de la cabeza. Todas deben mostrar al mismo jugador.
