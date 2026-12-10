extends Node3D

@export var num_rays: int = 180          # Risoluzione (180 raggi = 1 ogni 2°)
@export var max_range: float = 10.0      # Portata massima in metri (unità 3D)
@export var fov_degrees: float = 360.0   # Campo visivo (360° per LiDAR rotante)
@export var show_point_cloud: bool = false

@onready var multimesh_instance: MultiMeshInstance3D = $MultiMeshInstance3D
@onready var robot: RigidBody3D = $".."


var rays: Array[RayCast3D] = []
var scan_data: Array[Dictionary] = []

func _ready() -> void:
	_setup_rays()
	_setup_multimesh()

func _setup_rays() -> void:
	var start_angle := deg_to_rad(-fov_degrees / 2.0)
	var angle_step := deg_to_rad(fov_degrees) / float(num_rays)

	for i in num_rays:
		var ray := RayCast3D.new()
		var angle := start_angle + i * angle_step
		
		# Direzione sul piano orizzontale (X, Z)
		ray.target_position = Vector3(cos(angle), 0.0, - sin(angle)) * max_range
		ray.exclude_parent = true
		
		# Evita che il raggio colpisca il corpo fisico del robot
		if get_parent() is CollisionObject3D:
			ray.add_exception(get_parent())
			
		add_child(ray)
		rays.append(ray)

func _setup_multimesh() -> void:
	if multimesh_instance and multimesh_instance.multimesh:
		multimesh_instance.multimesh.instance_count = num_rays

func _process(_delta: float) -> void:
	scan_data.clear()
	for i in rays.size():
		var ray := rays[i]
		if ray.is_colliding():
			var hit_point := ray.get_collision_point()
			var distance := robot.global_position.distance_to(hit_point)
			scan_data.append({
				"hit": true,
				"distance": distance,
				"point": hit_point
			})
			_update_point_visual(i, hit_point, true)
		else:
			scan_data.append({
				"hit": false,
				"distance": -1,
				"point": to_global(ray.target_position)
			})
			_update_point_visual(i, Vector3.ZERO, false)
			
	var floats := PackedFloat32Array()
	floats.resize(scan_data.size())
	for i in scan_data.size():
		floats[i] = scan_data[i]["distance"]
	#print(floats)
	var packet: PackedByteArray = floats.to_byte_array()
	DDS.publish('LIDAR', DDS.DDS_TYPE_BLOB, packet)
	
func _update_point_visual(index: int, global_hit: Vector3, visible_point: bool) -> void:
	if not show_point_cloud or not multimesh_instance or not multimesh_instance.multimesh:
		return
		
	if visible_point:
		# Posiziona la sfera nel punto d'impatto (convertito in coordinate locali)
		var local_pos := multimesh_instance.to_local(global_hit)
		multimesh_instance.multimesh.set_instance_transform(index, Transform3D(Basis(), local_pos))
	else:
		# Se non colpisce nulla, rimpicciolisce la sfera a zero per nasconderla
		multimesh_instance.multimesh.set_instance_transform(index, Transform3D(Basis().scaled(Vector3.ZERO), Vector3.ZERO))
