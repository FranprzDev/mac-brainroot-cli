# tiktok-view-camera

Layout 3-panel para macOS:
- Verde: TikTok (izquierda grande)
- Azul: terminal activa (`codex`/`claude`) arriba derecha
- Amarillo: preview de cámara abajo derecha

## Uso

```bash
tiktok-now --codex
tiktok-now --claude
```

Con ese comando:
1. Se aplica layout automático de 3 paneles.
2. Se abre TikTok en panel verde.
3. La terminal invocante queda en panel azul.
4. Se abre preview de cámara en panel amarillo y gestos activos.

## Flags útiles

```bash
tiktok-now --codex --camera-index 1
tiktok-now --codex --cooldown 1.5
tiktok-now --codex --gesture-debug
tiktok-now --codex --no-camera-preview
tiktok-now --codex --no-gestures
```
