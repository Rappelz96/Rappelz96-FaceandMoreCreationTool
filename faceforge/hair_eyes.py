"""Keep a face's own eyes when its hair model is replaced.

Some faces carry eye balls or eye shadow inside the hair model.  A new hairstyle replaces that model, so those meshes
are appended to the new one, with their materials, vertex layout and bones.  Only records of the known kinds are
copied from one model to the other; nothing is invented."""
import copy

import numpy as np

from .hair import _is_eye


def _string(model, text):
    if text not in model.strings:
        model.strings.append(text)
    return model.strings.index(text)


def _box(model, source, index):
    model.bounding_boxes.append(copy.copy(source.bounding_boxes[index]))
    return len(model.bounding_boxes) - 1


def _bone(model, source, index):
    """Index in `model` of the source's bone, added by name (with its parents) when it is not there."""
    bone = source.bones[index]
    name = source.strings[bone.name]
    for i, own in enumerate(model.bones):
        if model.strings[own.name] == name:
            return i
    added = copy.copy(bone)
    added.parent = _bone(model, source, bone.parent) if bone.parent >= 0 else -1
    added.name = _string(model, name)
    added.bbox = _box(model, source, bone.bbox)
    model.bones.append(added)
    return len(model.bones) - 1


def _material(model, source, index):
    instance = copy.copy(source.material_instances[index])
    material = copy.copy(source.materials[instance.material])
    material.name = _string(model, source.strings[material.name])
    material.technique = _string(model, source.strings[material.technique])
    model.materials.append(material)
    instance.name = _string(model, source.strings[instance.name])
    instance.material = len(model.materials) - 1
    first = len(model.material_parameters)
    for p in source.material_parameters[instance.first_texture:instance.first_texture + instance.texture_count]:
        texture = copy.copy(source.textures[p.ref])
        texture.name = _string(model, source.strings[texture.name])
        texture.path = _string(model, source.strings[texture.path])
        model.textures.append(texture)
        added = copy.copy(p)
        added.name, added.ref = _string(model, source.strings[p.name]), len(model.textures) - 1
        model.material_parameters.append(added)
    second = len(model.material_parameters)
    for p in source.material_parameters[instance.first_parameter:instance.first_parameter + instance.parameter_count]:
        added = copy.copy(p)
        added.name, added.ref = _string(model, source.strings[p.name]), len(model.parameter_values)
        model.parameter_values = np.vstack([model.parameter_values, source.parameter_values[p.ref]])
        model.material_parameters.append(added)
    instance.first_texture, instance.first_parameter = first, second
    model.material_instances.append(instance)
    return len(model.material_instances) - 1


def _layout(model, source, index):
    layout = copy.copy(source.vertex_layouts[index])
    streams = source.vertex_streams[layout.first_stream:layout.first_stream + layout.stream_count]
    count = sum(s.element_count for s in streams)
    elements = source.vertex_elements[layout.first_element:layout.first_element + count]
    for s in streams:
        if s.buffer >= len(model.buffer_headers) or model.buffer_headers[s.buffer].is_index:
            raise ValueError('the hair models do not share the vertex buffers')
    layout.first_stream, layout.first_element = len(model.vertex_streams), len(model.vertex_elements)
    model.vertex_streams.extend(copy.copy(s) for s in streams)
    model.vertex_elements.extend(copy.copy(e) for e in elements)
    model.vertex_layouts.append(layout)
    return len(model.vertex_layouts) - 1


def keep_eyes(own, new):
    """Append the eye meshes of the face's `own` hair model to the `new` one.  Returns how many."""
    return append_meshes(own, new, [i for i in range(len(own.meshes)) if _is_eye(own.material_of(i))])


def append_meshes(own, new, picked):
    """Append the meshes `picked` of the `own` hair model to the `new` one.  Returns how many."""
    for i in picked:
        mesh = own.meshes[i]
        record = copy.copy(mesh.record)
        record.material_instance = _material(new, own, record.material_instance)
        record.format = _layout(new, own, record.format)
        group = copy.copy(own.bone_groups[record.bone_group])
        used = [_bone(new, own, b) for b in group.used()]
        group.bones = tuple(used) + tuple(group.bones[len(used):])
        new.bone_groups.append(group)
        record.bone_group = len(new.bone_groups) - 1
        lods = own.lod_infos[0].lod_count if getattr(own, 'lod_infos', None) else 0
        first = record.first_lod_range
        record.first_lod_range = len(new.lod_ranges)
        new.lod_ranges.extend(copy.copy(r) for r in own.lod_ranges[first:first + lods])
        entry = next(e for e in own.mesh_group_entries if e.first_mesh <= i < e.first_mesh + e.mesh_count)
        mesh_group = copy.copy(own.mesh_groups[entry.mesh_group])
        mesh_group.name = _string(new, own.strings[mesh_group.name])
        mesh_group.parent = 0 if new.mesh_groups else -1
        new.mesh_groups.append(mesh_group)
        added = copy.copy(entry)
        added.mesh_group, added.mesh_count, added.first_mesh = len(new.mesh_groups) - 1, 1, len(new.meshes)
        added.bbox = _box(new, own, entry.bbox)
        new.mesh_group_entries.append(added)
        new.mesh_records.append(record)
        new.meshes.append(type(mesh)(record, {k: v.copy() for k, v in mesh.vertices.items()}, mesh.indices.copy()))
    return len(picked)
