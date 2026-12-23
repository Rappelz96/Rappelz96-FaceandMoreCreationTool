"""The whole textured 3D view on the graphics card: the card colours and blends every pixel, only the finished picture
is read back.  Shares the context and the switches of gpu_raster; every failure returns None and the caller draws the
view the older way.  (A file of its own: the updaters of 0.70-0.72 do not accept a changed gpu_raster.py.)"""
import numpy as np

from . import gpu_raster
from .gpu_raster import LOG, MAX_SIDE, MIN_PIXELS, _CACHE_MAX, _context, _local, _quad_program, available

# ------------------------------------------------------------------ a whole textured view on the card
SURFACE_VERTEX = """
#version 330
in vec3 position;      // x, y in clip space, z = depth scaled to -1..1
in vec3 normal;
in vec2 uv;
in float depth;
uniform bool underlay;         // dense hair behind everything opaque: kept in the far half of the depth range
out vec3 v_normal;
out vec2 v_uv;
out float v_depth;
void main() { gl_Position = vec4(position.xy, underlay ? position.z * 0.5 + 0.5 : position.z * 0.5 - 0.5, 1.0); v_normal = normal; v_uv = uv; v_depth = depth; }
"""
SURFACE = """
#version 330
in vec3 v_normal;
in vec2 v_uv;
in float v_depth;
uniform sampler2D image;
uniform bool textured;
uniform bool alpha_test;
uniform bool underlay;
uniform bool hair;             // one see-through layer behind `previous` and in front of `solid`
uniform sampler2D previous;
uniform sampler2D solid;
uniform bool flood;
uniform vec3 light_dir;
uniform vec3 background;
layout(location = 0) out vec4 colour;
layout(location = 1) out vec4 distance;
float shade(vec3 n) {
    if (!flood) return clamp(0.55 + 0.45 * (hair ? abs(n.z) : n.z), 0.0, 1.0);
    float d = dot(n, light_dir);
    return clamp(0.42 + 0.7 * (hair ? abs(d) : max(d, 0.0)), 0.0, 1.1);
}
void main() {
    if (hair) {
        ivec2 p = ivec2(gl_FragCoord.xy);
        if (v_depth <= texelFetch(previous, p, 0).r + 1e-5) discard;
        if (v_depth >= texelFetch(solid, p, 0).r) discard;
    }
    float light = shade(v_normal);
    distance = vec4(underlay ? 1e30 : v_depth);        // the underlay hides no hair layer
    if (hair) {
        vec4 c = textured ? texture(image, v_uv) : vec4(0.0);
        float a = clamp(c.a / 255.0, 0.0, 1.0);
        colour = vec4(c.rgb * light * a, a);
        return;
    }
    vec4 c = textured ? texture(image, v_uv) : vec4(170.0, 150.0, 140.0, 255.0);
    if (underlay && c.a <= 127.0) discard;
    vec3 rgb = c.rgb * light;
    if (alpha_test && c.a <= 127.0) rgb = background;
    colour = vec4(rgb, 1.0);
}
"""
UNDER = """
#version 330
uniform sampler2D layer;
out vec4 result;
void main() { result = texelFetch(layer, ivec2(gl_FragCoord.xy), 0); }
"""
FINISH = """
#version 330
uniform sampler2D solid;       // the opaque picture, 0..255
uniform sampler2D hair;        // rgb: hair colour so far, a: how much still shines through
out vec4 result;
void main() {
    ivec2 p = ivec2(gl_FragCoord.xy);
    ivec2 up = ivec2(p.x, textureSize(solid, 0).y - 1 - p.y);       // rows are read back top first
    vec4 h = texelFetch(hair, up, 0);
    vec3 c = h.rgb + h.a * texelFetch(solid, up, 0).rgb;
    result = vec4(floor(clamp(c, 0.0, 255.0)) / 255.0, 1.0);
}
"""


def _picture_texture(ctx, image):
    """The texture of a float RGBA image on the card, uploaded once (same cache as texture_lookup)."""
    cache = _local.__dict__.setdefault('textures', {})
    entry = cache.get(id(image))
    if entry is None or entry[0] is not image:
        if len(cache) >= _CACHE_MAX:
            for old in cache.values():
                old[1].release()
            cache.clear()
        texture = ctx.texture((image.shape[1], image.shape[0]), 4, np.ascontiguousarray(image, np.float32).tobytes(),
                              dtype='f4')
        texture.filter = (ctx.LINEAR, ctx.LINEAR)
        texture.repeat_x = texture.repeat_y = False
        entry = cache[id(image)] = (image, texture)
    return entry[1]


def draw_view(parts, images, size, rotation, centre, mpp, background, light_dir, layers):
    """The whole textured view as Head.render draws it, on the card: opaque parts, then `layers` see-through hair
    layers front to back.  images: per part a float (H, W, 4) texture in 0..255 or None.  Returns uint8
    (size, size, 3), or None when the graphics card cannot be used."""
    if not available() or size * size < MIN_PIXELS or size > MAX_SIDE or not parts:
        return None
    made = []

    def keep(item):
        made.append(item)
        return item

    try:
        ctx = _context()
        if not hasattr(_local, 'surface'):
            _local.surface = ctx.program(vertex_shader=SURFACE_VERTEX, fragment_shader=SURFACE)
        program = _local.surface
        rotation = np.asarray(rotation, np.float64)
        moved = [(p.pos @ rotation.T, p.nrm @ rotation.T) for p in parts]
        depths = [-pos[:, 2] for pos, _ in moved]
        low = min(float(d.min()) for d in depths)
        span = max(max(float(d.max()) for d in depths) - low, 1e-9)
        meshes = []
        for part, (pos, nrm), depth, image in zip(parts, moved, depths, images):
            data = np.empty((len(pos), 9), np.float32)
            data[:, 0] = ((pos[:, 0] - centre[0]) / mpp + size / 2) / size * 2.0 - 1.0
            data[:, 1] = 1.0 - (size / 2 - (pos[:, 1] - centre[1]) / mpp) / size * 2.0
            data[:, 2] = (depth - low) / span * 1.98 - 0.99
            data[:, 3:6] = nrm
            data[:, 6:8] = part.uv
            data[:, 8] = depth
            vbo = keep(ctx.buffer(data.tobytes()))
            ibo = keep(ctx.buffer(np.ascontiguousarray(part.faces, np.int32).tobytes()))
            vao = keep(ctx.vertex_array(program, [(vbo, '3f 3f 2f 1f', 'position', 'normal', 'uv', 'depth')], ibo))
            picture = None if image is None else _picture_texture(ctx, image)
            meshes.append((bool(part.alpha_test), vao, picture))

        def target():
            colour = keep(ctx.texture((size, size), 4, dtype='f4'))
            distance = keep(ctx.texture((size, size), 1, dtype='f4'))
            for item in (colour, distance):
                item.filter = (ctx.NEAREST, ctx.NEAREST)
            fbo = keep(ctx.framebuffer([colour, distance], keep(ctx.depth_renderbuffer((size, size)))))
            return fbo, colour, distance

        def draw(chosen, hair):
            program['hair'].value = hair
            for alpha_test, vao, picture in chosen:
                program['textured'].value = picture is not None
                program['alpha_test'].value = alpha_test
                if picture is not None:
                    picture.use(location=0)
                vao.render()

        program['image'].value, program['previous'].value, program['solid'].value = 0, 1, 2
        program['flood'].value = light_dir is not None
        if light_dir is not None:
            direction = np.asarray(light_dir, np.float64)
            program['light_dir'].value = tuple(float(v) for v in direction / np.linalg.norm(direction))
        program['background'].value = tuple(float(v) for v in background)
        see_through = [m for m in meshes if m[0]] if layers else []
        solid = [m for m in meshes if not m[0]] if layers else meshes

        base, base_colour, base_distance = target()
        base.use()
        ctx.enable(ctx.DEPTH_TEST)
        ctx.disable(ctx.BLEND)
        ctx.depth_func = '<'
        base.clear(depth=1.0)
        base_colour.write(np.full((size, size, 4), (*background, 1.0), np.float32).tobytes())
        base_distance.write(np.full((size, size), 1e30, np.float32).tobytes())
        program['underlay'].value = True               # dense strands show beyond the outline of the head
        draw(see_through, False)
        program['underlay'].value = False
        draw(solid, False)

        total = keep(ctx.texture((size, size), 4, dtype='f4'))
        total.filter = (ctx.NEAREST, ctx.NEAREST)
        collected = keep(ctx.framebuffer([total]))
        collected.use()
        collected.clear(0.0, 0.0, 0.0, 1.0)
        if see_through:
            under, quad = _quad_program(UNDER)
            front = [target(), target()]
            before = keep(ctx.texture((size, size), 1, np.full((size, size), -1e30, np.float32).tobytes(), dtype='f4'))
            for layer in range(layers):
                fbo, colour, distance = front[layer % 2]
                fbo.use()
                ctx.enable(ctx.DEPTH_TEST)
                ctx.disable(ctx.BLEND)
                fbo.clear(depth=1.0)
                colour.write(bytes(size * size * 16))
                distance.write(np.full((size, size), 1e30, np.float32).tobytes())
                before.use(location=1)
                base_distance.use(location=2)
                draw(see_through, True)
                before = distance
                collected.use()                    # add behind what is there
                ctx.disable(ctx.DEPTH_TEST)
                ctx.enable(ctx.BLEND)
                ctx.blend_func = (ctx.DST_ALPHA, ctx.ONE, ctx.ZERO, ctx.ONE_MINUS_SRC_ALPHA)
                colour.use(location=0)
                under['layer'].value = 0
                quad.render(mode=ctx.TRIANGLE_STRIP)
            ctx.disable(ctx.BLEND)

        finish, quad = _quad_program(FINISH)
        out = keep(ctx.texture((size, size), 3))
        final = keep(ctx.framebuffer([out]))
        final.use()
        ctx.disable(ctx.DEPTH_TEST)
        ctx.disable(ctx.BLEND)
        base_colour.use(location=0)
        total.use(location=1)
        finish['solid'].value, finish['hair'].value = 0, 1
        quad.render(mode=ctx.TRIANGLE_STRIP)
        return np.frombuffer(final.read(components=3, alignment=1), np.uint8).reshape(size, size, 3).copy()
    except Exception:  # noqa: BLE001 (use the slower path)
        LOG.info('GPU view not used', exc_info=True)
        gpu_raster._broken = True
        return None
    finally:
        for item in reversed(made):
            item.release()
