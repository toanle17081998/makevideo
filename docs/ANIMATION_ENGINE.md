# Animation engine

The renderer is a seek-safe function of `(scene, character, time, images, energy)`.
It must not read wall-clock time or random state. Preview and exported frames call the same function.

Presets in the Lite slice:
- idle: periodic subtle vertical displacement.
- talk: energy-sampled open/close mouth; strictly closed after measured narration.
- blink: deterministic periodic eyelid closure.
- wave: arm rotation around approved pivot; requires `role=arm`.
- point: arm rotation.
- nod: small whole-pose angular modulation.

No walk/run/sit/IK/pickup claims. Imported flat images cannot meaningfully wave without a separate arm.
Manual rig changes are stored with the character and invalidate scene cache. Parent transforms are ordered independently of drawing z order.

Speech fallback uses RMS energy windows, not phonemes. Vietnamese accuracy needs a narrated reference test; this is not equivalent to Rhubarb phoneme recognition.
