import bpy, math
bpy.ops.wm.read_factory_settings(use_empty=True); s=bpy.context.scene; s.world=bpy.data.worlds.new("w"); s.world.use_nodes=True
bpy.ops.mesh.primitive_plane_add(size=20); bpy.ops.mesh.primitive_monkey_add(location=(0,0,1)); m=bpy.context.object
mat=bpy.data.materials.new("m"); mat.use_nodes=True; b=mat.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value=(.05,.3,.15,1); b.inputs["Roughness"].default_value=.3; m.data.materials.append(mat)
m.rotation_euler=(0,0,0); m.keyframe_insert("rotation_euler",frame=1); m.rotation_euler=(0,0,3.14); m.keyframe_insert("rotation_euler",frame=60)
bpy.ops.object.light_add(type="AREA",location=(3,-3,5)); l=bpy.context.object; l.data.energy=800; l.data.size=3; l.rotation_euler=(.6,.4,0)
bpy.ops.object.camera_add(location=(0,-7,2.4),rotation=(math.radians(78),0,0)); s.camera=bpy.context.object
