LithtechDTX

LithtechDTX is a tool for batch recompressing LithTech ".DTX" texture files that are stored as uncompressed 32-bit BGRA images.

The main purpose of the tool is to reduce the size of compatible textures by converting them from uncompressed 32-bit BGRA data ("BPPIdent == 3") into DXT-compressed texture formats that LithTech engines already understand.

Depending on the texture and the selected compression mode, files can be converted to either DXT1 or DXT5.

This can significantly reduce texture storage requirements compared to keeping the original textures in an uncompressed 32-bit format.

---

What It Does

LithTech games and applications can store textures inside ".DTX" files using different pixel formats.

LithtechDTX looks for textures stored as:

- Uncompressed 32-bit BGRA
- "BPPIdent == 3"

Compatible textures can then be recompressed into one of the supported DXT formats:

- DXT1
- DXT5

The resulting files use "BPPIdent" values that are already recognized and supported by the LithTech engine, meaning the textures can remain compatible with the existing engine format instead of requiring a new or custom texture implementation.

---

Why Use DXT Compression?

Uncompressed 32-bit textures require a significant amount of storage.

For example, a texture stored in 32-bit BGRA uses four bytes per pixel before considering mipmaps and other texture data.

DXT compression reduces the amount of data required to store the texture while keeping it in a format designed for real-time graphics.

Depending on the selected format:

- DXT1 provides higher compression and is generally suitable for textures without a full alpha channel.
- DXT5 is intended for textures that require interpolated alpha information.

Using DXT compression can substantially reduce the size of texture files and, depending on how the engine handles texture data, may also reduce memory and loading requirements.

---

Supported Input Format

LithtechDTX currently targets ".DTX" textures stored as:

- 32-bit BGRA
- Uncompressed
- "BPPIdent == 3"

Textures using other internal formats are not the primary target of this tool and may not be supported.

The tool is intended specifically for converting compatible uncompressed LithTech textures into engine-supported DXT formats.

---

Output Formats

DXT1

DXT1 is the more compact of the two supported compression formats.

It is generally useful for textures that:

- Do not require a full alpha channel
- Use opaque graphics
- Can tolerate DXT color compression
- Need the smallest possible output size

Because DXT1 uses less storage than uncompressed BGRA data, it can provide a major reduction in texture size.

---

DXT5

DXT5 provides compressed color data while also supporting a more detailed alpha channel.

It is generally the better choice for textures that contain:

- Transparency
- Semi-transparent pixels
- Smooth alpha transitions
- Interface elements with alpha
- Effects or textures requiring opacity information

DXT5 usually produces larger files than DXT1, but it preserves significantly more useful alpha information.

---

Batch Processing

LithtechDTX is designed for batch recompression.

Instead of manually converting textures one at a time, the tool can process multiple compatible ".DTX" files as part of the same operation.

This makes it useful when working with:

- Large game texture directories
- Extracted LithTech game assets
- Texture modification projects
- Game restoration projects
- Storage optimization
- Large collections of uncompressed ".DTX" textures

Batch processing is particularly useful when an entire directory contains textures using the same uncompressed "BPPIdent == 3" format.

---

Engine Compatibility

The output formats are based on "BPPIdent" values that the LithTech engine already understands.

This is one of the main goals of the tool.

Rather than introducing a new texture format or requiring modifications to the engine's texture loading system, LithtechDTX converts compatible textures into existing DXT formats supported by the engine.

This makes the tool useful for projects where maintaining compatibility with the original engine is important.

---

Use Cases

LithtechDTX can be useful for:

- Reducing the size of LithTech texture collections
- Recompressing extracted ".DTX" assets
- Optimizing texture storage
- Modding LithTech-based games
- Game preservation and restoration projects
- Preparing modified textures for use with compatible engines
- Converting large collections of uncompressed BGRA textures
- Experimenting with LithTech texture formats

---

Important Notes

The tool is intended specifically for ".DTX" textures that match the supported input format.

The input texture must be stored as:

Uncompressed 32-bit BGRA ("BPPIdent == 3")

Other ".DTX" variants may use different internal formats, compression methods, or layout information and should not automatically be assumed to be compatible with the same conversion process.

It is recommended to keep backups of the original texture files before performing large batch conversions.

---

Compression Trade-Offs

DXT compression reduces file size considerably, but it is a lossy compression method.

This means that converting a texture from uncompressed BGRA to DXT1 or DXT5 can introduce visual artifacts depending on the image.

Textures with:

- Fine gradients
- Sharp color transitions
- Small text
- Detailed UI elements

may show compression artifacts more easily than simpler textures.

Choosing between DXT1 and DXT5 should therefore depend on the texture and whether alpha information is required.

---

Summary

LithtechDTX provides a way to batch-convert compatible uncompressed LithTech ".DTX" textures from 32-bit BGRA ("BPPIdent == 3") into smaller, engine-supported DXT1 or DXT5 textures.

The goal is simple: reduce texture size while keeping the resulting files in formats that the LithTech engine already knows how to load.
