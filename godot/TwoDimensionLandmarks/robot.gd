extends Node3D

var vl : float = 0
var vr : float = 0
var theRobot : RigidBody3D
var left_motor : HingeJoint3D
var right_motor : HingeJoint3D

@export var num_rays: int = 360          # Risoluzione (es. 72 raggi = 1 ogni 5°)
@export var max_range: float = 4.0    # Portata massima del LiDAR in pixel
@export var fov_degrees: float = 360.0  # Campo visivo (360° per LiDAR rotante, 180° frontale, ecc.)
@export var draw_debug: bool = true     # Mostra i raggi a schermo per test

# Called when the node enters the scene tree for the first time.
func _ready():
	theRobot = $Body
	left_motor = $LeftMotor
	right_motor = $RightMotor
	DDS.subscribe("VL")
	DDS.subscribe("VR")
	left_motor["motor/enable"] = false
	right_motor["motor/enable"] = false
	left_motor["motor/target_velocity"] = 0
	right_motor["motor/target_velocity"] = 0


func _physics_process(_delta):
	pass
	#print(theRobot.global_position.x, " ", -theRobot.global_position.z, " ", theRobot.global_rotation.y)

		
# Called every frame. 'delta' is the elapsed time since the previous frame.
func _process(_delta):
	vl = DDS.read("VL")
	vr = DDS.read("VR")
	if vl != null and vr != null:
		left_motor["motor/enable"] = true
		right_motor["motor/enable"] = true
		left_motor["motor/target_velocity"] = vl
		right_motor["motor/target_velocity"] = vr
	
	var v = theRobot.linear_velocity.length()
	var w = theRobot.angular_velocity.y
	#print(theRobot.global_position)
	DDS.publish("X", DDS.DDS_TYPE_FLOAT, theRobot.global_position.x)
	DDS.publish("Y", DDS.DDS_TYPE_FLOAT, -theRobot.global_position.z)
	DDS.publish("Theta", DDS.DDS_TYPE_FLOAT, theRobot.global_rotation.y)
	DDS.publish("V", DDS.DDS_TYPE_FLOAT, v)
	DDS.publish("W", DDS.DDS_TYPE_FLOAT, w)
