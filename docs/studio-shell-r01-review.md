# §E Studio Shell R01 — review-only checkpoint

## Design references
- Epic Games, [Unreal Editor Interface](https://dev.epicgames.com/documentation/unreal-engine/unreal-editor-interface): keep common commands discoverable; preserve the viewport, contextual details, and native project actions.
- Epic Games, [Level Editor](https://dev.epicgames.com/documentation/unreal-engine/level-editor-in-unreal-engine): task-specific modes and clear viewport/inspector separation.
- Blender, [Workspaces](https://docs.blender.org/manual/en/latest/interface/window_system/workspaces.html): use task-focused layouts and let each mode retain its own native editors and data.

R01 keeps §E's own visual identity and original draggable Orbit wheel. The default §wyvel Studio Directory provides all seven real studio entries in named workflow groups, visible descriptions, current studio cue, search, Projects, §C Chat, and Account. Orbit is one tap away and the explicitly selected view persists locally. It dispatches the original adapter select/utility methods; it does not invent new studio modes or bypass native guards.

The existing per-studio tool menu gets readable responsive command cards while retaining native action targets, availability, Escape and focus-trap behavior. The Model Studio's separate model-tools wheel remains intact. The shared crown and navigation strip receive a restrained slate/teal treatment rather than another competing ornamental layer. Existing mobile and game controls, editor state, VR controllers, role-based imports, project persistence and gameplay remain untouched.

Build an isolated candidate from SE636 or the held #603 compatible overlay using:
`python scripts/patch_studio_shell_r01.py --source <existing-overlay> --output <new-overlay>`

No stage, merge, deployment, data migrations, or claim of actual headset verification. Browser QA and final author review must precede any candidate promotion.
