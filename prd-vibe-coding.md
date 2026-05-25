# PRD - Vibe Coding con TikTok en pantalla dedicada

## 1. Objetivo
Tener un entorno de codeo de alta continuidad con 4 ventanas de terminal y una acción automática que enfoque TikTok al disparar un comando/prompt.

## 2. Usuario objetivo
Desarrollador que trabaja en sesiones largas y quiere alternar rápido entre terminales y TikTok sin fricción manual.

## 3. Problema
Cambiar manualmente entre apps/espacios rompe el flujo. Se necesita una transición inmediata y repetible.

## 4. Solución
Automatización local en macOS:
- Script de setup para levantar 4 terminales.
- Script de foco que trae TikTok al frente en Chrome.
- Integración opcional con alias/hotkey para disparo instantáneo.

## 5. Alcance MVP
- 4 ventanas de terminal listas para trabajo.
- TikTok Web abierto y enfocable por script.
- Un comando único (`focus_tiktok.sh`) para llevar TikTok al frente.

## 6. Fuera de alcance MVP
- Control nativo de app móvil TikTok desde iPhone.
- IA de cámara/gestos para scroll.
- Orquestación compleja multi-monitor con reglas avanzadas.

## 7. Requisitos funcionales
1. Crear/activar 4 terminales automáticamente.
2. Abrir/activar TikTok Web en Chrome.
3. Permitir invocar foco por comando corto/alias.
4. Tiempo de ejecución total < 5 segundos en máquina estándar.

## 8. Requisitos no funcionales
- Sin dependencias externas obligatorias en MVP.
- Repetible en cada inicio de sesión.
- Bajo mantenimiento.

## 9. Métricas de éxito
- 100% de ejecuciones del script con foco correcto a TikTok.
- Setup inicial completo en menos de 2 minutos.
- Reducción de interacción manual (alt-tab/click) > 80%.

## 10. Riesgos
- Permisos de automatización bloqueados por macOS.
- Cambios de UI en Chrome/TikTok que afecten detección de pestaña.
- Diferencias entre iTerm2 y Terminal.app.

## 11. Roadmap
1. MVP actual (scripts locales).
2. v1.1: hotkey global (`skhd`) para foco TikTok.
3. v1.2: reglas por monitor/espacio (`yabai`).
4. v1.3: comando wrapper para disparar prompt + foco TikTok en una sola acción.

## 12. Definición de Done
- `setup_vibe_workspace.sh` crea el layout base.
- `focus_tiktok.sh` lleva TikTok al frente consistentemente.
- Documentación de uso y troubleshooting disponible.
