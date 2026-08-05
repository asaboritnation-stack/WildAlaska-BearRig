# OSO — Rig plantígrado + librería de locomoción

Proyecto: **WildAlaska** (vía paralela)
Malla base: `stylized-black-bear-cartoon` (Envato) — *Ursus americanus* estilizado
Herramienta: Blender 5.2 LTS. Todo generado por script y verificado por medición.

---

## Archivos

| Archivo | Qué es |
|---|---|
| `bear_rigged.blend` | Malla + esqueleto + IK + skinning. **El rig.** |
| `bear_locomotion.blend` | El rig + tres acciones: `OSO_Caminar`, `OSO_Trotar`, `OSO_Galopar` |
| `export/OSO_rig_locomocion.fbx` | Para UE 5.8. 34 huesos, 3 takes, texturas embebidas |
| `video/oso_caminar.mp4` · `oso_trotar.mp4` · `oso_galopar.mp4` | Playblasts |
| `video/oso_caminata_texturizado.mp4` | Cycles con textura (versión antigua del ciclo) |
| `ref/`, `check34/`, `check_gaits/` | Overlays del esqueleto y contact sheets |
| `bear_walk.blend` | **Obsoleto.** Primer ciclo, con orden de pisada distinto. Bórralo. |

---

## Esqueleto — 38 huesos, 32 deformadores

```
root                        (control de suelo, avance)
└── COG                     (control maestro: balanceo, rolido, cabeceo)
    ├── pelvis
    │   ├── femur_L/R → tibia_L/R → tarsus_L/R → backpaw_L/R
    │   └── tail_01 → tail_02
    └── spine_01 → spine_02 → spine_03 → spine_04 → chest
        ├── scapula_L/R  [FLOTANTE] → humerus → radius → carpus → frontpaw
        └── neck_01 → neck_02 → head → { jaw, ear_L/R }

ctrlF_L/R · ctrlB_L/R    controles de pie: posición = dónde pisa, rotación = cómo rueda
```

### Decisiones anatómicas

**Plantígrado.** `femur → tibia → tarsus → backpaw`, calcáneo apoyado. El pie trasero
mide 372 mm y apoya entero. Riggeado como digitígrado el andar no sería de oso.

**Escápula flotante** colgando de `chest`, padre del húmero. Gira 12–18° en fase con el
avance de la pata: es el balanceo de hombros del oso, y además amplía el alcance del IK
porque desplaza la propia articulación.

**Bisagra pura en codo y rodilla.** `lock_ik_y` + `lock_ik_z` y `align_roll((0,1,0))`
para que el eje X local coincida con el X global. Sin pole targets: el zigzag de la pose
de reposo define el plano de flexión sin ambigüedad.

---

## Las tres cosas que hubo que corregir

Ninguna se ve en un contact sheet. Las tres salieron de medir frame a frame.

### 1. El pie arrastraba (126 mm de patinaje)

Los huesos del pie colgaban de la cadena IK, así que heredaban la rotación que el solver
imponía al antebrazo: el pie giraba estando apoyado y **arrastraba los dedos**.

Corregido con un **Copy Rotation en espacio de mundo** desde el control del pie. Por eso
`ctrlF`/`ctrlB` se construyen con **la misma orientación de reposo** que `carpus`/`tarsus`:
así la restricción es neutra en la pose base. El pie obedece al control, no a la pata.

### 2. La pose de reposo no dejaba margen al IK

Con el codo en su sitio "natural", la cadena delantera medía 679 mm para una distancia
recta hombro→carpo de 639 mm: **94% de extensión en reposo**. Cualquier subida del cuerpo
sobreextendía el IK, el pie se despegaba y volvía el patinaje. Reducir la zancada no
servía de nada — de hecho la empeoraba.

Corregido desplazando codo y rodilla fuera de la línea articulación–pie, lo que **alarga
la cadena sin mover sus extremos**:

| | Antes | Ahora |
|---|---|---|
| Cadena delantera | 679 mm | **725 mm** |
| Cadena trasera | 860 mm | **918 mm** |
| Extensión en reposo | 94% | **88%** |

### 3. Los dedos atravesaban el suelo (−29 mm)

No era la fórmula de compensación sino una **discontinuidad**: al pasar de apoyo a vuelo
se reseteaba la altura del tobillo a cero mientras el pie seguía rotado en despegue de
dedos. La penetración seguía exactamente al ángulo de despegue (−18/−24/−29 mm para
14°/20°/24°).

Corregido haciendo que la compensación dependa **sólo del ángulo actual del pie**, nunca
de la fase. Resultado: `z` mínimo del pie = **+30,0 mm** en las tres marchas, que es
exactamente su altura de reposo.

---

## Marchas

| Acción | Frames | Zancada | Duty | Velocidad | Alcance IK |
|---|---|---|---|---|---|
| `OSO_Caminar` | 80 (2×40) | 1,00 m | 0,60 | **0,75 m/s** | 96,0% |
| `OSO_Trotar` | 72 (3×24) | 1,30 m | 0,45 | **1,62 m/s** | 97,2% |
| `OSO_Galopar` | 54 (3×18) | 0,97 m | 0,32 | **1,62 m/s** | 99,2% |

**Caminar** — secuencia lateral BL·FL·BR·FR con las patas del mismo lado a sólo 0,18 de
fase. Ese acercamiento, entre la marcha lateral pura (0,25) y la ambladura (0,00), da el
bamboleo del oso. Balanceo lateral 42 mm y rolido 4,2°.

**Trotar** — pares diagonales simultáneos, dos suspensiones cortas por ciclo.

**Galopar** — transverso: traseras primero (0,00 · 0,12), luego delanteras (0,45 · 0,57),
suspensión en [0,89 – 1,00]. La subida vertical usa una onda apuntada (`bob_pow=3`) en
vez de una cosenoide: el cuerpo va bajo durante el apoyo y se lanza en el despegue. Con
cosenoide simple subía 84 mm con las manos aún en el suelo y el IK no daba la longitud.

El cabeceo del galope es **negativo**: al caer del vuelo el frente baja para que las manos
alcancen el suelo. Con el signo invertido el hombro subía 136 mm justo en el instante de
plantar, y ninguna zancada lo arreglaba.

### Por qué el galope no es más rápido que el trote

Las zancadas no son una elección estética: están **auto-calibradas por medición** al
alcance real del IK (`tune.py` barre zancadas hasta que ninguna pata supere el 99,5% de
su cadena estando apoyada). Este oso estilizado tiene las patas cortas para su cuerpo, así
que el galope se queda en 0,97 m de zancada. Un grizzly real, con patas más largas,
admitirá zancadas bastante mayores con el mismo rig.

---

## Uso

1. `bear_locomotion.blend`, modo Pose. Cambia de acción en el Dope Sheet.
2. `root` — desplaza al animal. `COG` — el peso del cuerpo; todo cuelga de aquí.
3. `ctrlF_L/R`, `ctrlB_L/R` — posición = dónde pisa; rotación = cómo rueda el pie.
4. `scapula_L/R` — el balanceo de hombro. No lo dejes quieto.
5. `spine_*`, `neck_*`, `head` — FK directo. Patas siempre en IK, sin conmutador.

### FBX para UE 5.8

Exportado con `use_armature_deform_only` y animación horneada, así que llegan 34 huesos
(los 32 deformadores + `root` + `COG`) y los controles IK se quedan fuera — que es lo
correcto. Verificado reimportando: 3 takes, 5.270 quads, 32 grupos de vértices, material
y las tres texturas embebidas.

Se exporta la **malla base sin subdividir** (5.270 quads). Si la quieres a 84k, cambia
`use_mesh_modifiers=True` en `export_fbx.py`.

---

## Limitaciones

- **La malla no es un oso realista.** *Ursus americanus* estilizado, sin joroba escapular,
  sin definición muscular, un solo set de texturas 2K. Es **proxy de rig**, no asset héroe.
- **Asimetría de 3 mm** en la malla original. No se corrigió: los pesos automáticos se
  calculan por separado en cada lado. Sí importaría si espejases pesos a mano.
- **Sin cara.** `jaw` y `ear_L/R` deforman, pero no hay blend shapes de labios, párpados
  ni nariz.
- **Sin músculo ni piel deslizante.** Skinning lineal. El oso real necesita capa de
  deslizamiento (delta mush + jiggle).
- **Sin pelaje.** Por diseño: el groom va después de aprobar la actuación.

---

## Regenerar

Scripts en el scratchpad de la sesión, en este orden:

```
build_rig2.py    esqueleto + IK + skinning        -> bear_rigged.blend
tune.py          calibra zancadas y crea acciones -> bear_locomotion.blend
playblast_gaits.py  playblasts Workbench (~47 s las tres)
export_fbx.py    FBX para UE
verify_final.py  reimporta el FBX y lo comprueba
```

`tune.py` es la fuente de verdad de los parámetros de marcha, e incluye la verificación.
Los playblasts van en Workbench: 160 frames en 25 s. Cycles en CPU cuesta 2,2 s/frame en
esta máquina (iGPU sin VRAM utilizable).
