"""Optional graphics-card rasterizer for the 3D views.

The triangle ids, barycentric weights and depth of every pixel are drawn by the graphics card (OpenGL through the
`moderngl` package) instead of the numpy rasterizer in `raster.py`; texturing and shading stay on the CPU.  It is a
drop-in for `rasterize_view`: the same arguments, the same three results.  Everything that can go wrong (no package, no
driver, no context in this thread, a card that refuses the buffers) returns None and the caller uses the CPU version.
Switch it off with the environment variable FACEFORGE_GPU=0."""
import logging
import os
import threading

import numpy as np

LOG = logging.getLogger(__name__)
_local = threading.local()          # an OpenGL context belongs to the thread that made it
_broken = False
MIN_PIXELS = 128 * 128             # smaller pictures are quicker on the CPU than the set-up of a context
MAX_SIDE = 8192

VERTEX = """
#version 330
in vec3 position;      // x, y in clip space, z = depth scaled to -1..1
in vec3 corner;        // (1,0,0), (0,1,0), (0,0,1): interpolated, the barycentric weights
in float depth;        // the real depth of the vertex
out vec3 weights;
out float real_depth;
void main() {
    gl_Position = vec4(position, 1.0);
    weights = corner;
    real_depth = depth;
}
"""
FRAGMENT = """
#version 330
in vec3 weights;
in float real_depth;
uniform sampler2D previous;
uniform bool peel;
uniform vec2 size;
layout(location = 0) out vec4 result;
layout(location = 1) out int triangle;
void main() {
    if (peel && real_depth <= texelFetch(previous, ivec2(gl_FragCoord.xy), 0).r + 1e-5) discard;
    result = vec4(weights, real_depth);
    triangle = gl_PrimitiveID + 1;
}
"""


def available():
    if _broken or os.environ.get('FACEFORGE_GPU', '1') == '0':
        return False
    from . import performance
    options = performance.current_options()
    return options['mode'] != 'cpu' and not options['energy_saving']       # the performance settings can switch it off


def _context():
    ctx = getattr(_local, 'ctx', None)
    if ctx is None:
        import moderngl
        ctx = moderngl.create_standalone_context()
        _local.ctx = ctx
        _local.program = ctx.program(vertex_shader=VERTEX, fragment_shader=FRAGMENT)
        LOG.info('GPU rasterizer: %s', ctx.info.get('GL_RENDERER'))
    return ctx


def renderer_name():
    """Name of the graphics card used, or None."""
    try:
        return _context().info.get('GL_RENDERER') if available() else None
    except Exception:  # noqa: BLE001 (any failure means: no GPU path)
        return None


def rasterize(tri, width, height, depth, min_depth=None):
    """Same results as raster.rasterize_view: (tri_id (H, W) int32, -1 = empty; bary (H, W, 3) float32; zbuf (H, W)
    float64, inf = empty).  Returns None when the graphics card cannot be used."""
    global _broken
    if not available() or depth is None or width * height < MIN_PIXELS or max(width, height) > MAX_SIDE:
        return None
    tri = np.asarray(tri, np.float64)
    depth = np.asarray(depth, np.float64)
    if len(tri) == 0 or len(tri) >= 2 ** 31 - 2:
        return None
    try:
        ctx = _context()
        program = _local.program
        low, high = float(depth.min()), float(depth.max())
        span = max(high - low, 1e-9)
        count = len(tri)
        data = np.empty((count, 3, 7), np.float32)
        data[:, :, 0] = tri[:, :, 0] / width * 2.0 - 1.0
        data[:, :, 1] = 1.0 - tri[:, :, 1] / height * 2.0
        data[:, :, 2] = (depth - low) / span * 1.98 - 0.99          # inside the clip volume, smaller = nearer
        data[:, :, 3:6] = np.eye(3, dtype=np.float32)
        data[:, :, 6] = depth
        vbo = ctx.buffer(data.reshape(-1).tobytes())
        vao = ctx.vertex_array(program, [(vbo, '3f 3f 1f', 'position', 'corner', 'depth')])
        colour = ctx.texture((width, height), 4, dtype='f4')
        index = ctx.texture((width, height), 1, dtype='i4')
        depth_buffer = ctx.depth_renderbuffer((width, height))
        fbo = ctx.framebuffer([colour, index], depth_buffer)
        previous = None
        try:
            fbo.use()
            ctx.enable(ctx.DEPTH_TEST)
            ctx.depth_func = '<'
            fbo.clear(0.0, 0.0, 0.0, 1e30, depth=1.0)
            program['peel'].value = min_depth is not None
            if min_depth is not None:
                previous = ctx.texture((width, height), 1, np.ascontiguousarray(
                    np.where(np.isfinite(min_depth), min_depth, -1e30)[::-1], np.float32).tobytes(), dtype='f4')
                previous.use(location=0)
                program['previous'].value = 0
            vao.render(vertices=count * 3)
            raw = np.frombuffer(colour.read(), np.float32).reshape(height, width, 4)[::-1]
            ids = np.frombuffer(index.read(), np.int32).reshape(height, width)[::-1] - 1
        finally:
            for item in (previous, fbo, depth_buffer, index, colour, vao, vbo):
                if item is not None:
                    item.release()
        ids = np.ascontiguousarray(ids)
        empty = ids < 0
        bary = np.ascontiguousarray(raw[..., :3])
        bary[empty] = 0.0
        zbuf = raw[..., 3].astype(np.float64)
        zbuf[empty] = np.inf
        return ids, bary, zbuf
    except Exception:  # noqa: BLE001 (no driver, no context, refused buffers: use the CPU)
        LOG.info('GPU rasterizer not used', exc_info=True)
        _broken = True
        return None


# ------------------------------------------------------------------ interpolation and texturing on the card
QUAD = """
#version 330
in vec2 corner;
void main() { gl_Position = vec4(corner, 0.0, 1.0); }
"""
INTERPOLATE = """
#version 330
uniform isampler2D ids;        // (W, H) triangle id, -1 = empty
uniform sampler2D weights;     // (W, H) barycentric weights
uniform isampler2D faces;      // vertex numbers of the triangles, 4096 per row
uniform sampler2D values;      // per-vertex values (4 channels), 4096 per row
out vec4 result;
ivec2 at(int i) { return ivec2(i % 4096, i / 4096); }
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    int t = texelFetch(ids, p, 0).r;
    if (t < 0) { result = vec4(0.0); return; }
    ivec3 f = texelFetch(faces, at(t), 0).rgb;
    vec3 w = texelFetch(weights, p, 0).rgb;
    result = texelFetch(values, at(f.x), 0) * w.x + texelFetch(values, at(f.y), 0) * w.y
           + texelFetch(values, at(f.z), 0) * w.z;
}
"""
TEXTURE = """
#version 330
uniform sampler2D uvs;         // (W, H) texture coordinates, in 0..1
uniform sampler2D image;       // the texture, bilinear, clamped
out vec4 result;
void main() { result = texture(image, texelFetch(uvs, ivec2(gl_FragCoord.xy), 0).rg); }
"""
_CACHE_MAX = 24


def _quad_program(fragment):
    """Compile `fragment` with the full-screen quad (once per thread and shader)."""
    key = 'quad_' + str(hash(fragment))
    if not hasattr(_local, key):
        ctx = _context()
        program = ctx.program(vertex_shader=QUAD, fragment_shader=fragment)
        vbo = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], np.float32).tobytes())
        setattr(_local, key, (program, ctx.vertex_array(program, [(vbo, '2f', 'corner')])))
    return getattr(_local, key)


def _grid(data, channels, dtype):
    """Lay a (N, channels) array out as a texture 4096 wide (a lookup table the shaders index with i)."""
    rows = max(1, -(-len(data) // 4096))
    padded = np.zeros((rows * 4096, channels), dtype)
    padded[:len(data)] = data
    return padded, rows


def _full_pass(program, vao, size, channels=4):
    ctx = _context()
    width, height = size
    target = ctx.texture((width, height), channels, dtype='f4')
    fbo = ctx.framebuffer([target])
    try:
        fbo.use()
        ctx.disable(ctx.DEPTH_TEST)
        vao.render(mode=ctx.TRIANGLE_STRIP)
        return np.frombuffer(target.read(), np.float32).reshape(height, width, channels).copy()
    finally:
        fbo.release()
        target.release()


def interpolate(values, faces, tri_id, bary):
    """The GPU version of raster.interpolate (values (V, C) with C <= 4); None when it cannot be used."""
    global _broken
    values = np.asarray(values)
    height, width = tri_id.shape
    if not available() or width * height < MIN_PIXELS or values.ndim != 2 or values.shape[1] > 4 or len(faces) == 0:
        return None
    try:
        ctx = _context()
        program, vao = _quad_program(INTERPOLATE)
        channels = values.shape[1]
        face_data, face_rows = _grid(np.asarray(faces, np.int32), 3, np.int32)
        four = np.zeros((len(values), 4), np.float32)           # the shader wants four channels
        four[:, :channels] = values
        value_data, value_rows = _grid(four, 4, np.float32)
        made = []
        def upload(array, size, components, dtype, location):
            texture = ctx.texture(size, components, np.ascontiguousarray(array).tobytes(), dtype=dtype)
            texture.filter = (ctx.NEAREST, ctx.NEAREST)
            texture.use(location=location)
            made.append(texture)
            return texture
        try:
            upload(tri_id.astype(np.int32), (width, height), 1, 'i4', 0)
            upload(bary.astype(np.float32), (width, height), 3, 'f4', 1)
            upload(face_data.reshape(face_rows, 4096, 3), (4096, face_rows), 3, 'i4', 2)
            upload(value_data.reshape(value_rows, 4096, 4), (4096, value_rows), 4, 'f4', 3)
            for name, location in (('ids', 0), ('weights', 1), ('faces', 2), ('values', 3)):
                program[name].value = location
            out = _full_pass(program, vao, (width, height))
        finally:
            for texture in made:
                texture.release()
        return out[..., :channels]
    except Exception:  # noqa: BLE001
        LOG.info('GPU interpolation not used', exc_info=True)
        _broken = True
        return None


def texture_lookup(image, uv):
    """Bilinear colours of `image` (H, W, 4 float, 0..255) at texture coordinates uv (h, w, 2) in 0..1, for the whole
    picture at once: (h, w, 4) float32.  None when the graphics card cannot be used."""
    global _broken
    height, width = uv.shape[:2]
    if not available() or width * height < MIN_PIXELS or image.ndim != 3 or image.shape[2] != 4:
        return None
    try:
        ctx = _context()
        program, vao = _quad_program(TEXTURE)
        cache = _local.__dict__.setdefault('textures', {})
        entry = cache.get(id(image))
        if entry is None or entry[0] is not image:
            if len(cache) >= _CACHE_MAX:
                for old in cache.values():
                    old[1].release()
                cache.clear()
            texture = ctx.texture((image.shape[1], image.shape[0]), 4, np.ascontiguousarray(image, np.float32).tobytes(), dtype='f4')
            texture.filter = (ctx.LINEAR, ctx.LINEAR)
            texture.repeat_x = texture.repeat_y = False
            entry = cache[id(image)] = (image, texture)
        coordinates = ctx.texture((width, height), 2, np.ascontiguousarray(uv, np.float32).tobytes(), dtype='f4')
        coordinates.filter = (ctx.NEAREST, ctx.NEAREST)
        try:
            coordinates.use(location=0)
            entry[1].use(location=1)
            program['uvs'].value = 0
            program['image'].value = 1
            return _full_pass(program, vao, (width, height))
        finally:
            coordinates.release()
    except Exception:  # noqa: BLE001
        LOG.info('GPU texturing not used', exc_info=True)
        _broken = True
        return None
