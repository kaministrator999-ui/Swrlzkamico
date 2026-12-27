# Lanternreach VR R06 — readability and camera framing

Owner said the actual VR menu should be readable without enlarging the screenshot and asked how the graphics look. Isolated R05 high-resolution comparison uses 2560×1440 stereo, render-scale preference 0.9, 1024 shadow size enabled, IWER emulated Quest 3. Actual B14 world and Nyx R11 starter at spawn are visible: character detail is recognizable but distant, stone tiling/repeated seams and angular foliage are obvious, and lighting is flat. This revision improves readability and framing; it does not claim to replace town materials or geometry, fix all lighting, or prove physical headset performance.

- Fixed camera direction remains identical; distance drops from 6.6684 to 5.3347 m (20% closer). Keep UI-plane eye distance unchanged using the camera-depth offset, so panel geometry and comfortable interaction distance do not move with hero zoom.
- The left skill panel grows vertically from 720 to 960 canvas units. Direction orb radius grows from 49 to 73 (49% larger diameter); active orb from 51 to 80. The increase fits the stereo frustum without moving equipment, inventory or stats. Larger labels, stronger contrast, and mipmapped, anisotropic canvas textures reduce aliasing; equipment slots remain distinct and item placeholders remain truthful.
- Lowered closed status hint to clear the inventory bubble, with actual stereo rectangle checks.
- 10×6 empty backpack, real starter stats and existing controller/assignment semantics retained. Real equipment items and class abilities/casting still not implemented.

R05 exact runtime input SHA-256: 05ed34b858bbf32f91caf459b268b731ff5918ac4aacb3f8787f804a9a740010.
R06 runtime output SHA-256: 2366d315009d868eb29d80417b178235695421f82a2ff29038947e5ece0642be (10,859,893 bytes). Both HTML and UV modules unchanged. Exact overlay builds and existing R07 contract and circular/skill unit tests pass locally. Private native high-resolution actual rendering test requires authorized fixtures; no private fixture or account data committed.
 
Build: `python3 scripts/build_lanternreach_vr_inventory_r06_review.py --output <new-path>`. Unit: `node scripts/test_lanternreach_vr_skill_r06.cjs`. Native high-resolution isolated test: `node scripts/qa_lanternreach_vr_spatial_r06.cjs <private-fixture-config>`. Held review only; physical headset comfort, graphics throughput, and live staging/promotion remain pending.
