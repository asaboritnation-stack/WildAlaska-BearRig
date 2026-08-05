# OSO — Especificación de adquisición, esqueleto y congelamiento

Proyecto: WildAlaska (paralelo)
Especie objetivo: **Ursus arctos horribilis** (grizzly) o **Ursus arctos middendorffi** (Kodiak)
Estado: Fase 0 — adquisición de malla base

---

## 1. Descalificadores — NO comprar si el modelo tiene

- Topología **triangulada** o con ngons en zonas de deformación
- Scan crudo sin retopología (por bonito que se vea en las fotos)
- **Pelaje horneado en la geometría** — fur cards, planos de pelo, mechones modelados.
  Necesitamos piel limpia. El groom lo generamos nosotros.
- Sin UVs, o UVs con solapamientos
- Todo fusionado en un solo objeto (ojos, lengua, dientes, garras sin separar)
- Solo versión de escultura (millones de polígonos, sin malla de baja)
- Rig incluido tipo auto-rig (Mixamo y similares) — están hechos para bípedos,
  no sirven para un cuadrúpedo plantígrado. Se ignora y se rehace.
- Licencia sin derecho a modificación o uso comercial

## 2. Requisitos duros

| Requisito | Valor |
|---|---|
| Topología | 100% quads en zonas de deformación |
| Densidad malla de animación | 20.000 – 80.000 polys |
| Simetría | Simétrico en X |
| Escala | Real, en metros |
| Normales | Limpias, sin caras invertidas |
| Formato | FBX/OBJ **+ archivo nativo** (.blend / .ma / .ztl) |

**Edge loops concéntricos obligatorios en:**
hombro · codo · carpo (muñeca) · cadera · rodilla · tarso (talón) · cuello ·
base de mandíbula · comisura de labios · párpados

**Geometría separada:**
ojos (esferas reales, no planos texturizados) · lengua · dientes · garras · encías

## 3. Verificación anatómica (mirar las fotos del producto)

Esto distingue un grizzly de un oso negro reetiquetado:

- [ ] **Joroba escapular** presente y pronunciada
- [ ] **Perfil facial cóncavo** ("plato" facial). El oso negro lo tiene recto → descartar
- [ ] **Garras delanteras largas** (8–10 cm) y rectas, no curvas cortas
- [ ] **Orejas pequeñas, redondas y bajas**
- [ ] **Plantas traseras alargadas** — es plantígrado, apoya todo el pie
- [ ] Masa concentrada adelante (el grizzly es delantero, no trasero como un perro)

## 4. Deseable (no bloqueante)

- Displacement / normal maps de piel y poros
- Versión high-poly para hornear detalle
- Referencia de esqueleto interno

---

## 5. Especificación del esqueleto

Jerarquía de deformación. El control rig va encima y es mucho más simple.

```
root
└─ COG
   └─ pelvis
      ├─ tail_01 → tail_02 → tail_03
      ├─ femur_L/R → tibia_L/R → tarsus_L/R → metatarsus_L/R → digit_01..05_L/R
      └─ spine_01 → spine_02 → spine_03 → spine_04 → spine_05 (chest)
         ├─ scapula_L/R  [FLOTANTE]
         │  └─ humerus → radius → carpus → metacarpus → digit_01..05
         ├─ hump_01/02   [driven by scapula_L/R]
         └─ neck_01 → neck_02 → neck_03 → head
            ├─ jaw → tongue_01..03
            ├─ eye_L/R  + párpados (blend shapes)
            ├─ nose / labios (blend shapes)
            ├─ jowl_L/R (papada)
            └─ ear_L/R
```

### Puntos no negociables

**Plantígrado.** El calcáneo toca el suelo. La cadena trasera es
femur → tibia → **tarsus (talón, apoyado)** → metatarsus → dedos.
Si lo riggeas como perro (digitígrado, talón elevado) el caminar nunca será de oso.

**Escápula flotante.** Sin clavícula funcional. `scapula` se desliza sobre la caja
torácica y es padre de `humerus`. No la pegues rígida al pecho — ese deslizamiento
ES el balanceo característico del andar.

**La joroba es músculo.** `hump_01/02` se hinchan y desplazan con el movimiento
escapular. Si queda geometría muerta, el oso parece un disfraz.

**Columna asimétrica en rigidez.** Lumbar (spine_01–02) flexible, torácica
(spine_03–05) rígida. No repartas la rotación por igual.

**Garras.** No retráctiles — forman parte del último falange. No se animan aparte.

**Cara.** El hocico del oso tiene enorme movilidad de labios y nariz.
Eso va en blend shapes, no en huesos.

**Piel suelta.** La piel se desliza sobre el cuerpo. No se resuelve con skinning:
requiere capa de deslizamiento (delta mush + jiggle, o tejido simulado).

Conteo estimado: 150–250 joints de deformación.

---

## 6. Hoja de congelamiento (fijar ANTES de tocar nada)

Esto es lo único que bloquea el trabajo en paralelo con WildAlaska.

| Parámetro | Valor |
|---|---|
| Altura a la cruz (en 4 patas) | 1,15 m |
| Largo nariz → cola | 2,20 m |
| Altura erguido en 2 patas | 2,60 – 2,80 m |
| Masa implícita | ~350 kg |
| Unidades de modelado | metros |
| Up-axis | **PENDIENTE** — Z-up (UE) vs Y-up (Maya/Blender) |
| Autoridad del skeleton | **PENDIENTE** — qué DCC manda |
| Formato de cache | Alembic (.abc) |
| Rest pose | Cuadrúpedo neutro. Patas al ancho de hombros/caderas, cabeza en línea con la columna, boca cerrada, garras apoyadas. **NO T-pose.** |

---

## 7. Gates

| Gate | Qué se aprueba | Qué queda congelado |
|---|---|---|
| G1 | Malla base + rig + rango de movimiento | Topología y esqueleto |
| G2 | **Actuación** (caminar, correr, girar, incorporarse) | Cache Alembic del cuerpo |
| G3 | Músculo, grasa, jiggle | Cache de deformación |
| G4 | Groom + simulación de fibras | Cache de pelo |
| G5 | Shading y luz | Render |

Regla: retroceder de G2 invalida todo el cache de pelo aguas abajo.

## 8. Nota para animación

Los animadores trabajan sin pelaje, pero **con proxy de silueta**: malla que
representa el volumen que ocupará el pelo (5–15 cm según zona).
Sin eso se calculan contactos y siluetas que el pelaje después contradice.
