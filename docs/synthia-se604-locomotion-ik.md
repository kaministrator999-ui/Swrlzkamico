# SE604 — natural locomotion and independent arm tracking

- Native 44-joint rig and four armor followers retained. Idle/walk/run use lower resting arms and opposite-side arm/leg swing; skin weights, geometry, UVs and textures unchanged.
- Separate transient arm IK layer: controller targets in world space, two-bone solve with reach clamping, wrist quaternion, grip finger curl, return to authored pose on tracking loss. Preview VR arm IK button in existing lab.
- Candidate run 46326635680 passed desktop and mobile; actual 12-view contact sheets inspected per profile. Five native clips, pause, loop closure, zero seam separation. Minimum sampled triangle area ratio 0.25705; no sampled floor penetration. Synthetic calibrated XR adapter reached tested targets within 1e-5 model units; lower-body and saved pose unchanged.
- Scene SHA256 bacfd269bb83f38cc47505c19b4ef70dd21dc9c6294c86c0006dbbe6c60327e1; clean runtime SHA256 355da88ca50077440887bdb2deac08f936f36f4c7700459a0175deb1e5053589.
- Release run 46330211673. Production promotion and live screenshot approval not asserted until actual receipts are reviewed.
- Remaining: gameplay XR frame caller and reference-space calibration, physical Quest testing, foot IK and movement root. Synthetic frame adapter tests are not headset tests. Running knee guard still projects slightly in flexion; future collision/pose review needed.
