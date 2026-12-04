# Character engine

Characters are reusable approved data, not hardcoded mascot branches. Each has identity description, palette, negative rules, image references and ordered layers.

Layer transforms use normalized local coordinates; each layer has an ID, optional parent, position, pivot, rotation, scale, opacity, z and visibility. Validation rejects cycles and missing parents. Local transforms inherit recursively.

## Raster import
PNG/JPEG/WebP only in the first slice. Decode, verify dimension/pixel limits, retain original bytes, re-encode a sanitized PNG for rendering. SVG and PSD are deliberately rejected until safe flattening is implemented.

An imported single image is a full-body pose layer. It can translate/bob/nod; independently moving an arm requires an approved arm layer. Manual face calibration can add eye/mouth shapes, but may cover existing artwork: this must be reviewed. No claim of automatic high-quality segmentation.

## Identity
Original uploads remain unchanged. Project-level operations do not recolor or regenerate character pixels. AI only selects existing actions. Approved separate logo assets can be layers. The original test robot carries no EAUT logo and is not an EAUT reference.

EAUT target profile: chibi cow robot, cyan/navy/white, blue horns, yellow antenna, pink inner ears, round eyes, friendly expression, robot clothing and original EAUT chest logo. It remains pending original reference/approval.
