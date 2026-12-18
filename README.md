# StickBound

Juego de artillería por turnos para **dos jugadores locales**, inspirado en Gunbound. Cada jugador controla un equipo de **3 stickmen** y debe eliminar a todos los del rival usando bombas, altura y física parabólica.

Hecho con **Python + pygame-ce**, ventana fija de 1280 × 720.

---

## Requisitos

- Python 3.10 o superior
- pygame-ce 2.5.8 o superior

## Instalación y ejecución

```bash
pip install -r requirements.txt
python main.py
```

En Windows también podés hacer doble clic en **`Jugar.bat`**.

---

## Cómo se juega

### 1. Menú

| Acción | Cómo |
| --- | --- |
| Elegir el lado de Jugador 1 | Clic en **Izquierda / Derecha**, o `←` / `→`, o `A` / `D` |
| Activar/desactivar destrucción del terreno | Clic en la tarjeta o `T` |
| Cambiar de mapa | Clic en la tarjeta o `M` |
| Comenzar | Clic en **Jugar**, o `Enter` / `Espacio` / `Z` |

Jugador 1 siempre es **azul** y Jugador 2 siempre es **rojo**. Si P1 elige la izquierda, P2 queda automáticamente a la derecha, y viceversa. Las teclas de cada jugador no cambian según el lado del mapa.

### 2. Piedra, papel o tijera

Cada jugador elige en secreto y al mismo tiempo:

| Jugador | Piedra | Papel | Tijera |
| --- | --- | --- | --- |
| Jugador 1 | `A` | `S` | `D` |
| Jugador 2 | `7` | `8` | `9` |

- Las elecciones se revelan cuando ambos eligieron.
- Si empatan, se repite la ronda.
- El ganador coloca primero y también dispara primero.

### 3. Colocación

- Los jugadores colocan **3 stickmen cada uno**, alternando turnos.
- Solo se puede colocar en la **mitad propia** del mapa.
- Mové el stickman con `A` / `D` si sos Jugador 1, o con `←` / `→` si sos Jugador 2.
- Confirmá con `Espacio` o `Z` (Jugador 1) o con `0` (Jugador 2). También podés hacer clic directamente sobre el terreno.
- El fantasma verde/rojo indica si la posición es válida.
- No se puede colocar un stickman demasiado cerca de otro.
- Al completar los 6 stickmen empieza la batalla.

### 4. Batalla

Cada jugador tiene su propio bloque de teclas:

| Acción | Jugador 1 (azul) | Jugador 2 (rojo) |
| --- | --- | --- |
| Mover a la izquierda / derecha | `A` / `D` | `←` / `→` |
| Subir / bajar el ángulo | `W` / `S` | `↑` / `↓` |
| Cargar el disparo | Mantener `Espacio` | Mantener `0` |
| Lanzar el disparo | `Z` o soltar `Espacio` | Soltar `0` |
| Cambiar de arma (escopeta) | `E` | `Enter` |
| Disparar la escopeta | `Z` o `Espacio` | `0` |
| Volver al menú | `Esc` | `Esc` |

- La barra de **movimiento** se gasta mientras caminás y se recarga al comenzar tu siguiente turno. Si llega a cero, no podés moverte hasta el próximo turno.
- **Escopeta**: se desbloquea para un jugador cuando elimina a un stickman rival, y es de **un solo uso**. Mientras la tiene disponible su movimiento es **ilimitado**, puede cambiar de arma con su tecla correspondiente y disparar un tiro. Es un disparo directo (sin viento): si acierta en la **cabeza** del enemigo es **K.O. instantáneo** con chorro de sangre, sin importar la vida que le quede; si acierta en el cuerpo hace **25** de daño. Con la escopeta el ángulo puede bajar hasta **-40°**. Después de dispararla desaparece para siempre y no se puede volver a desbloquear. En el HUD, la ranura de la escopeta aparece gris cuando está bloqueada y dorada cuando está lista para usarse.
- La barra de **carga** se llena mientras mantenés la tecla de carga. Cuanto más cargada, mayor la velocidad inicial del disparo.
- El ángulo se ajusta entre 8° y 82°.
- Hay **20 segundos por turno**. El temporizador se pausa mientras la bomba vuela y mientras se resuelve el impacto.
- El **viento cambia cada 2 turnos**. Su fuerza va de **1 a 10** y su dirección se muestra con una flecha en la tarjeta superior. El viento desvía horizontalmente la bomba durante el vuelo.
- Si el tiempo se agota, se pierde el turno sin disparar.
- Después de cada disparo, el turno pasa al rival.
- En cada turno rota automáticamente el stickman activo entre los sobrevivientes del jugador.

### 5. Daño y victoria

- La explosión daña a **todos** los stickmen dentro del radio, incluidos los del propio equipo (fuego amigo).
- La altura del disparo define el daño: **tiro alto** (por encima de la mitad del mapa) suma un **30 %** (`¡TIRO ALTO! +30%`), **tiro medio** (alrededor de la mitad de altura) hace daño **normal** (`TIRO MEDIO`) y **tiro bajo** (por debajo de la franja media) reduce el daño un **50 %** (`TIRO BAJO · -50%`), incluso con impacto en la cabeza. Así conviene jugar con ángulos altos y aprovechar el viento.
- El **viento** se muestra en la tarjeta superior con un icono circular: el fondo indica la fuerza (relleno proporcional) con el valor `8/10` y una flecha muestra la dirección.
- El daño de la explosión depende de **dónde golpea** al stickman: en la **cabeza** hace mucho más (×1.45), en el **cuerpo** el daño normal (×1.0) y cerca de los **pies** muy poco (×0.35).
- El **terreno protege**: si hay un montículo entre la explosión y el stickman, la línea queda bloqueada y recibe muchísimo menos daño (×0.15, aparece `CUBIERTO`).
- La barra de vida de cada stickman va de **verde → amarillo → rojo**.
- **Láser definitivo (ultimate)**: cuando a un jugador le queda **un solo stickman**, se le desbloquea un láser rojo y delgado que atraviesa todo (stickmen y terreno) en línea recta, sin destruir el terreno, y hace **80 de daño** a cada enemigo que toca. Es de un solo uso: al dispararlo desaparece para siempre. En el HUD su ranura aparece **gris** cuando no está disponible y **roja** cuando está listo.
- El terreno puede destruirse si la opción está activada: las explosiones abren cráteres y los stickmen vuelven a apoyarse sobre el nuevo suelo.
- Gana el jugador que elimina a los 3 stickmen rivales.
- El texto final es exactamente **`Player 1 wins`** o **`Player 2 wins`**.

En la pantalla final:

| Acción | Tecla / clic |
| --- | --- |
| Revancha | `Enter` / `R` / `Z` / `0` o botón |
| Volver al menú | `M` o botón |

---

## Mapas

Actualmente hay un mapa jugable:

- **Colinas de Cobalto**: terreno mayormente llano con lomas suaves para ganar altura.

El menú incluye un selector de mapas preparado para agregar más escenarios.

## Estructura del proyecto

```
StickBound/
├── main.py                 # Punto de entrada
├── requirements.txt        # Dependencias
├── Jugar.bat               # Lanzador para Windows
└── stickbound/
    ├── config.py           # Constantes, colores, mapas y reglas
    ├── terrain.py          # Generación y destrucción del terreno
    ├── entities.py         # Stickmen, bombas, partículas y explosiones
    ├── ui.py               # Fuentes, paneles, botones y barras
    ├── layout.py           # Posiciones de los menús
    ├── view.py             # Renderizado de todas las pantallas
    └── game.py             # Estados, entradas, física y turnos
```

## Notas

- Es un juego **solo para dos jugadores locales**; no incluye IA ni modo en línea.
- Ambos jugadores comparten el mismo teclado.
- `Esc` vuelve al menú en cualquier momento.

## Cambios recientes

- Ya no se ve dónde cae la bomba mientras cargas.
- El movimiento gasta más rápido y el stickman mira hacia donde camina.
- El daño depende de la altura del tiro (alto, medio, bajo) y de dónde golpea (cabeza, cuerpo, pies).
- El terreno puede proteger a un stickman si hay un montículo en medio.
- La bomba explota al tocar a cualquier stickman, aunque esté muy cargada.
- Se agregó la escopeta: se desbloquea al matar a uno, dura un disparo y mata de un tiro en la cabeza.
- Se agregó un láser definitivo cuando te queda un solo stickman: es de un solo uso y hace 80 de daño.
- El icono del viento ahora es un círculo con flecha y muestra la fuerza (por ejemplo 8/10).
