# WildAlaska — Bear Rig

Rig plantígrado y librería de locomoción para un oso, construidos íntegramente por script
en Blender 5.2 LTS y verificados por medición, no a ojo.

> **Este repo NO es el juego.** WildAlaska son dos cosas distintas con el mismo nombre:
> el **juego** es un proyecto de Unreal Engine 5.8 en C++ (valle de Alaska generado por
> código, con su propio `CLAUDE.md`), y vive en su propio repositorio. **Aquí solo está el
> rig del oso**: el pipeline de Blender que produce el esqueleto, las marchas y el FBX que
> el juego importa. La frontera entre ambos es ese FBX.

**Repositorio de uso personal.** No es un producto distribuible.

---

## Estado

| Capa | Estado |
|---|---|
| Malla base | ✅ adquirida (proxy estilizado, ver *Limitaciones*) |
| Esqueleto + IK | ✅ 44 huesos, 38 deformadores |
| Skinning | ✅ pesos automáticos, armature antes del Subsurf |
| Locomoción | ✅ caminar · trotar · galopar |
| **Movimiento secundario de carne (jiggle)** | ✅ muelle amortiguado horneado en huesos |
| **Proxy de volumen de pelaje** | ✅ silueta real con pelo, deformando con la animación |
| **Adaptación procedural a terreno** | ✅ raycast por pisada, cuerpo sobre el polígono de apoyo |
| Export a UE 5.8 | ✅ FBX con 3 takes, verificado por reimportación |
| Piel deslizante | ⚠️ investigada y **descartada** — ver abajo |
| **Pelaje real (groom + simulación)** | ❌ pendiente — siguiente capa |
| Cara (blend shapes) | ❌ pendiente |

---

## Qué hay aquí

```
assets/       bear_rigged.blend       malla + esqueleto + IK + skinning
              bear_locomotion.blend   + las tres acciones
              OSO_rig_locomocion.fbx  para UE 5.8
scripts/      pipeline completo, numerado en orden de ejecución
docs/         RIG.md            documentación técnica del rig
              SPEC-grizzly.md   spec de compra del oso realista definitivo
media/        overlays del esqueleto sobre la malla, contact sheets, playblasts
verification/ salida de máquina de los scripts de verificación
```

### Pipeline

```
04_build_rig.py     esqueleto + IK + jiggle + skinning -> bear_rigged.blend
05_tune_gaits.py    calibra zancadas y crea acciones   -> bear_locomotion.blend
09_bake_jiggle.py   hornea el muelle de la carne
10_volume_proxy.py  construye FUR_VOLUME
06_playblast.py     playblasts Workbench (~75 s las tres)
11_render_volume.py comparativa piel desnuda vs volumen con pelo
07_export_fbx.py    FBX para UE
08_verify_fbx.py    reimporta el FBX y lo comprueba
```

El orden importa: `09` y `10` van **después** de `05`, porque `05` recrea las
acciones desde cero.

Los `0x_` iniciales (`00`–`03`) son las herramientas de medición de la malla que se usaron
para colocar los huesos sobre landmarks reales en vez de a ojo.

`check_gaits.py` es el verificador: mide deslizamiento del pie apoyado, penetración del
suelo y alcance del IK, frame a frame, para las tres marchas.

---

## Marchas

| Acción | Frames | Zancada | Duty | Velocidad |
|---|---|---|---|---|
| `OSO_Caminar` | 80 (2×40) | 1,00 m | 0,60 | 0,75 m/s |
| `OSO_Trotar` | 72 (3×24) | 1,30 m | 0,45 | 1,62 m/s |
| `OSO_Galopar` | 54 (3×18) | 0,97 m | 0,32 | 1,62 m/s |

Las zancadas **no son una elección estética**: están auto-calibradas por medición al
alcance real de la cadena IK. `05_tune_gaits.py` barre zancadas hasta que ninguna pata
supere el 99,5% de su cadena estando apoyada.

---

## Verificación

Salida de máquina completa en `verification/gaits_verification.txt`. Resumen:

| Métrica | Caminar | Trotar | Galopar |
|---|---|---|---|
| Frames con el IK en tope apoyando | **0** | **0** | **0** |
| z mínimo del extremo del pie | +30,0 mm | +30,0 mm | +30,0 mm |
| Deslizamiento en fase plana | 17,5 mm | 0,0 mm | 0,9 mm |

`+30,0 mm` es exactamente la altura de reposo de la punta de la pata: no hay penetración
del suelo en ningún frame.

Los 17,5 mm de la caminata son mayores que los otros dos porque su `duty` de 0,60 hace que
la ventana de muestreo alcance el arranque del despegue de dedos, que es rodadura legítima
del pie, no arrastre. Con 0 frames en tope de IK, el pie no se despega en ningún momento.

---

## Las tres correcciones que costaron el rig

Ninguna se ve en un render. Las tres salieron de medir.

**1 · El pie arrastraba (126 mm).** Los huesos del pie colgaban de la cadena IK y heredaban
la rotación que el solver imponía al antebrazo: giraban estando apoyados y arrastraban los
dedos. Corregido con un *Copy Rotation en espacio de mundo* desde el control del pie, que
por eso se construye con la misma orientación de reposo que `carpus`/`tarsus`.

**2 · La pose de reposo no dejaba margen al IK.** La cadena delantera estaba al **94% de
extensión en reposo**; cualquier subida del cuerpo sobreextendía y el pie se despegaba.
Señal delatora: *reducir la zancada empeoraba el alcance*. Corregido desplazando codo y
rodilla fuera de la línea articulación–pie, lo que alarga la cadena (679→725 mm delante,
860→918 mm detrás) sin mover sus extremos.

**3 · Los dedos atravesaban el suelo (−29 mm).** No era la fórmula sino una discontinuidad:
al pasar de apoyo a vuelo se reseteaba la altura del tobillo mientras el pie seguía rotado
en despegue. La penetración seguía exactamente al ángulo (−18/−24/−29 mm para 14°/20°/24°).
Corregido haciendo que la compensación dependa sólo del ángulo actual del pie, nunca de la
fase.

Detalle completo en `docs/RIG.md`.

---

## Capas sobre el cuerpo

### Jiggle — movimiento secundario de carne

Seis huesos hoja dentro de la carne (`jiggle_belly`, `jiggle_brisket`,
`jiggle_jowl_L/R`, `jiggle_thigh_L/R`). Su desplazamiento se hornea como muelle
amortiguado que persigue con retardo la posición que tendrían si fueran rígidos.

**En huesos y no en soft body a propósito**: así viaja por FBX a UE. Una
simulación de tejido exigiría caché de vértices.

Dos cosas hubo que corregir, ambas visibles solo en los números:

- **El muelle corría en espacio de mundo**, así que avanzar a velocidad constante
  producía un retardo permanente de 28 mm. Falso: la carne se retrasa por
  **aceleración**, no por trasladarse. Ahora el muelle corre en el marco que viaja
  con el animal, descontando el avance del `root`.
- **Resonancia.** Con `k=140` el vientre tenía frecuencia natural 1,88 Hz, casi
  exactamente la del galope (1,67 Hz). La amplitud se disparaba y el recorte la
  dejaba pegada al tope todo el ciclo, que lee como rígido, no como carne. Rigidez
  más alta lo saca de resonancia y además es lo físico: la grasa no es tan elástica.

Amplitud máxima medida del vientre — la escala con la marcha es el objetivo:

| | Caminar | Trotar | Galopar |
|---|---|---|---|
| `jiggle_belly` | 3,9 mm | 28,4 mm | 75,0 mm |

Que la caminata apenas mueva la carne es correcto, no un defecto: un oso andando
tranquilo no tiene el vientre oscilando. El contraste con el galope es lo que
transmite el peso. Log completo en `verification/jiggle_verification.txt`.

El horneado es **idempotente**: borra las curvas previas antes de medir, porque si
no `frame_set` las restauraría y el muelle se acumularía sobre sí mismo.

### Adaptación procedural a terreno

`12_terrain_adapt.py` no reescribe el ciclo: le suma un delta. Cada pie se planta
**una vez** por apoyo, en el punto donde el raycast toca el terreno, y se queda
ahí. Raycastear cada frame y pegar el pie lo haría patinar en cuanto el terreno
suba o baje bajo él. En vuelo la altura interpola entre el punto que abandona y
el que va a pisar, y el pie rota para alinearse con la normal.

El cuerpo sigue la media de apoyos, con cabeceo y alabeo según el desnivel
delante-detrás e izquierda-derecha, más una **pasada iterativa de alivio**: mide
cuánto se pasa cada pata del alcance de su cadena y baja el cuerpo exactamente
eso. Bajar comprime las otras patas, y comprimir el IK sí sabe.

| | Caminar | Trotar | Galopar |
|---|---|---|---|
| Patinaje del tobillo | 0,0 mm | 0,0 mm | 0,0 mm |
| Alcance IK | 98,3% | 98,7% | 98,6% |
| Separación pie-terreno (fase plana) | +16 a +49 mm | +8 a +51 mm | +7 a +47 mm |

La referencia es +30,0 mm (el hueso de la punta va dentro de la carne). El ±20 mm
de dispersión es el residuo de apoyar una planta rígida de 25–37 cm muestreando
el terreno en un solo punto.

**Errores encontrados y corregidos:**

- `scene.ray_cast` traza contra **todo** lo que hay en la escena: desde arriba lo
  primero que encontraba era el lomo del propio oso, y las pisadas salían a
  +137 cm sobre un terreno que no pasa de +29. Hay que acotar al objeto terreno.
- Tres discontinuidades en la marcha base, todas detectadas con el detector de
  saltos por **segunda diferencia** (`check_pops.py`) y todas **preexistentes en
  plano**, no causadas por el terreno:
  - La curva de vuelo salía con `smoothstep`, de pendiente cero. Pero en apoyo el
    pie está quieto en el mundo, así que su desplazamiento local avanza al ritmo
    del cuerpo: al despegar adquiría de golpe toda la velocidad de avance.
    Sustituida por una **Hermite con la pendiente del apoyo en ambos extremos**,
    de modo que el pie sale y aterriza con velocidad relativa nula.
  - El arco de vuelo usaba `sin(πu)^0.85`. Un exponente menor que 1 tiene
    **pendiente infinita** en el origen: el pie despegaba con velocidad vertical
    ilimitada. Ahora `sin²`, con pendiente nula en las dos costuras.
  - La rampa de talón era lineal y el vuelo terminaba en −6° fijos mientras el
    apoyo arrancaba en −`heel`. En galope, 3° de salto de posición.

Resultado: de **15 saltos de 52 mm a 2 de 26 mm** en la caminata; trote y galope
quedan **limpios** (el galope venía de 139 mm).

### Piel deslizante — investigada y descartada

Se probaron tres hipótesis. **Las tres se midieron y ninguna mejoró nada.** Queda
escrito para que nadie las repita.

**1 · Delta mush (Corrective Smooth).** Añadido tras el Armature y antes del
Subsurf, factor 0,55, 12 iteraciones. Empeoró la métrica (peor compresión de cara
del 34% al 0,7% en la caminata) y, mirando los renders con cavity, **ondulaba el
lomo y la grupa**: bultos que no existen sin él. Suaviza un cage de 5.270 caras
que luego subdivide el Subsurf, y las dos operaciones pelean. Eliminado.

De paso corrigió mi diagnóstico: la "compresión de cara" que medía era **plegado
legítimo de piel**, no colapso de skinning. La deformación base está sana.

**2 · Reducir el peso de la escápula** (para que la piel la siga menos).
Medido en el marco del tórax —no del `root`, donde el movimiento común del cuerpo
tapa por completo el diferencial—:

| | Recorrido del hueso | Recorrido de la piel | Ratio |
|---|---|---|---|
| Antes | 154,6 mm | 15,4 mm | 10% |
| Con peso reducido a 0,55 | 154,6 mm | 14,3 mm | 9% |

**La piel ya deslizaba.** Los pesos automáticos dan a la escápula una influencia
mínima en la superficie porque el hueso está hundido en el cuerpo.

**3 · Aumentar el peso de la escápula** (para que la paletilla se marque, que era
el problema real que destapó la medición anterior). Con factor ×2,6 y ×4,0:
15,4 → 15,5 → 15,4 mm. Nada.

La razón es geométrica: los 133 vértices con peso de escápula se reparten a lo
largo del hueso y la mayoría caen cerca de su **cabeza, que es el pivote**. Ahí una
rotación no desplaza casi nada, por mucho peso que se le asigne.

**Conclusión accionable:** hacer que la paletilla se marque bajo el cuero exige
**extender la región de influencia** de la escápula hacia arriba, sobre el borde
dorsal — pintado de pesos por zona, no rebalanceo de los existentes. Es un trabajo
dirigido que merece la pena hacer sobre el grizzly definitivo, no sobre un proxy.

### Proxy de volumen de pelaje

`FUR_VOLUME` es una malla desplazada según la longitud de pelo por zona
(16–125 mm, media 42 mm), que representa la **silueta real** que tendrá el oso con
pelaje. Deforma con el mismo armature y los mismos pesos, así que sigue la
animación.

Existe porque la actuación debe planificarse sobre el volumen con pelo, no sobre
la piel desnuda: sin él se calculan contactos y siluetas que el pelaje después
contradice. Viene con `hide_render = True`; enciéndelo para ver la silueta.
Comparativa en `media/volume/comparativa.png`.

Las orejas llevan amortiguación aparte: con la longitud del lomo (123 mm) sus dos
caras se cruzaban y la oreja se invertía.

---

## Limitaciones conocidas

- **La malla no es un oso realista.** Es un *Ursus americanus* estilizado: sin joroba
  escapular, sin definición muscular, un solo set de texturas 2K. Funciona como **proxy de
  rig**, no como asset héroe. La spec de compra del grizzly definitivo está en
  `docs/SPEC-grizzly.md`.
- **Asimetría de 3 mm** en la malla original (ojos en X −0,069 / +0,066). No se corrigió
  porque los pesos automáticos se calculan por separado en cada lado.
- **Sin músculo ni piel deslizante.** Skinning lineal directo.
- **Sin pelaje.** Por diseño: el groom va después de aprobar la actuación corporal.
- **Sin cara.** `jaw` y `ear_L/R` deforman, pero no hay blend shapes.
- El galope no es más rápido que el trote porque este oso tiene las patas cortas para su
  cuerpo. Con el grizzly definitivo habrá que volver a correr la calibración.

---

## Para auditar

Puntos donde una segunda opinión aporta más:

1. **Convención de fases de marcha.** `05_tune_gaits.py` usa `gait_offset(t - ph)`, de modo
   que `ph` es el instante en que la pata planta. ¿Son correctas las secuencias declaradas
   (lateral con sesgo de ambladura, trote diagonal, galope transverso)?
2. **El criterio de alcance del IK.** Se exige ≤99,5% de la longitud de cadena estando
   apoyado. ¿Es demasiado permisivo en el despegue, donde la pata sí se extiende del todo?
3. **Las compensaciones `toe_lift` / `heel_lift`** están derivadas del brazo real del pie
   asumiendo rotación pura sobre el tobillo. Revisar la geometría.
4. **Skinning.** Son pesos automáticos sin retoque. Zonas críticas: axila, ingle, base del
   cuello y la unión escápula–tórax.
5. **La cadena alargada.** Codo y rodilla se movieron fuera de la línea natural para ganar
   alcance. ¿Quedan dentro del volumen de la malla en todo el rango de movimiento?

---

## Entorno

- Blender 5.2.0 LTS — `C:\Program Files\Blender Foundation\Blender 5.2\blender.exe`
- Todo headless: `blender -b archivo.blend --python script.py --factory-startup`
- Render en **CPU**: la máquina tiene una iGPU Radeon 840M con 411 MB de VRAM utilizable.
  Los playblasts van en Workbench (160 frames en 25 s); Cycles cuesta 2,2 s/frame.

Dos cambios de API de Blender 5.x que rompen scripts antiguos y que están sorteados en el
código: `action.fcurves` ya no existe (las acciones usan slots/channelbags, y **asignar
`.action` sin vincular `action_slot` deja la pose congelada sin dar error**), y la salida de
vídeo exige `image_settings.media_type = 'VIDEO'` antes de poder poner `file_format = 'FFMPEG'`.
