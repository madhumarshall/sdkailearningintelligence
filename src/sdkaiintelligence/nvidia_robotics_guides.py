"""Reviewed starter guides for NVIDIA robotics and simulation SDK workflows."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from sdkaiintelligence.sdk_guides import SdkTopic


def nvidia_robotics_guides(topic_type: type[SdkTopic]) -> tuple[SdkTopic, ...]:
    def guide(
        title: str,
        group: str,
        description: str,
        architecture: str,
        integration: str,
        api: str,
        example: str,
        expected: str,
        cautions: str,
        source: str,
        requirements: str,
    ) -> SdkTopic:
        return topic_type(
            title=title,
            group=group,
            description=description,
            architecture=architecture,
            integration=integration,
            api=api,
            example=example,
            expected=expected,
            cautions=cautions,
            requirements=requirements,
            source=source,
        )

    return (
        guide(
            "Isaac Sim application lifecycle",
            "Simulation fundamentals",
            "Start and stop an Isaac Sim application before importing simulation-dependent modules.",
            "Python launcher -> SimulationApp -> USD scene and physics engine -> controlled shutdown.",
            "1. Launch SimulationApp first.\n2. Import Isaac Sim APIs after launch.\n3. Step or play the world in a controlled loop.\n4. Close the app in finally.",
            "isaacsim.SimulationApp, World.step, SimulationApp.close",
            '''from isaacsim import SimulationApp

simulation_app = SimulationApp({"headless": True})
try:
    print("Isaac Sim initialized")
finally:
    simulation_app.close()''',
            "Initializes and closes a headless simulation application without loading an expensive scene.",
            "Isaac Sim must be launched in its supported Python/driver environment. Do not mix its Python with an unrelated venv.",
            "https://docs.isaacsim.omniverse.nvidia.com/latest/",
            "NVIDIA Isaac Sim installation, compatible GPU/driver, and the Isaac Sim Python environment.",
        ),
        guide(
            "World and physics stepping",
            "Simulation fundamentals",
            "Create a World, reset it, and advance physics deterministically.",
            "Scene objects -> USD/PhysX world -> fixed-step simulation -> robot state and sensors.",
            "1. Create World after SimulationApp.\n2. Add or load scene assets.\n3. Reset to initialize physics state.\n4. Step rendering and physics explicitly.",
            "World, world.reset, world.step",
            '''world = None  # construct World after SimulationApp starts

def advance(world, steps=10):
    world.reset()
    for _ in range(steps):
        world.step(render=True)
    return world.is_playing()''',
            "Resets then advances the scene; this fragment assumes an existing initialized World.",
            "Use fixed, recorded physics steps for repeatable tests. Do not drive physical hardware from an unvalidated simulation loop.",
            "https://docs.isaacsim.omniverse.nvidia.com/latest/python_scripting/manual/world.html",
            "Existing Isaac Sim SimulationApp and World object.",
        ),
        guide(
            "Synthetic data and sensors",
            "Perception and data",
            "Generate labeled camera, depth, segmentation, or lidar data for perception workflows.",
            "Simulation scene -> sensor/annotator -> generated frames -> training dataset.",
            "1. Define cameras and scene randomization.\n2. Attach approved annotators.\n3. Capture deterministic seeds and frame metadata.\n4. Validate distribution and labels before training.",
            "Replicator, annotators, randomization, camera sensors",
            '''def capture_frame(camera, annotators):
    frame = camera.get_rgba()
    labels = {name: reader.get_data() for name, reader in annotators.items()}
    return frame, labels''',
            "Shows the application boundary for a captured frame and label dictionary.",
            "Synthetic data can hide real-world gaps. Store camera, lighting, seed, and scene metadata for reproducibility.",
            "https://docs.isaacsim.omniverse.nvidia.com/latest/replicator_tutorials/",
            "Isaac Sim Replicator and a configured scene/camera; the fragment uses application-owned camera/readers.",
        ),
        guide(
            "Isaac ROS 2 bridge launch",
            "ROS 2 integration",
            "Connect robotics simulation or sensors to ROS 2 nodes through a launch description.",
            "Isaac/ROS bridge -> ROS 2 topics -> perception or control nodes.",
            "1. Run matching ROS 2 and Isaac ROS containers/packages.\n2. Define remappings and parameters.\n3. Launch one bounded graph.\n4. Verify topic rates and timestamps.",
            "launch.LaunchDescription, launch_ros.actions.Node",
            '''from launch import LaunchDescription
from launch_ros.actions import Node

def generate_launch_description():
    return LaunchDescription([
        Node(
            package="YOUR_ISAAC_ROS_PACKAGE",
            executable="YOUR_NODE",
            name="isaac_ros_node",
            remappings=[("/input", "/camera/image_raw")],
        )
    ])''',
            "Creates a ROS 2 launch description with an explicitly named Isaac ROS package/node placeholder.",
            "Replace placeholders with installed packages. Topic names, QoS, frames, and timestamps must match the robot/simulation graph.",
            "https://nvidia-isaac-ros.github.io/",
            "ROS 2, matching NVIDIA Isaac ROS packages/container, and verified remaps.",
        ),
        guide(
            "cuVSLAM and camera frames",
            "Perception and navigation",
            "Estimate pose from camera/IMU data while keeping TF frames, calibration, and timestamps consistent.",
            "Stereo/IMU sensor graph -> cuVSLAM -> pose/odometry -> navigation.",
            "1. Configure calibrated camera and IMU topics.\n2. Set frame IDs and time synchronization.\n3. Run cuVSLAM.\n4. Validate pose before any navigation command.",
            "Isaac ROS Visual SLAM / cuVSLAM nodes and ROS topics",
            '''def validate_pose(pose, expected_frame):
    if pose.frame_id != expected_frame:
        raise ValueError("unexpected pose frame")
    if pose.covariance_worse_than_limit:
        raise RuntimeError("pose not reliable enough for control")
    return pose''',
            "Shows an application safety gate around a pose message.",
            "Never feed unvalidated pose directly into actuator control. Review camera calibration, TF, covariance, and timestamp age.",
            "https://nvidia-isaac-ros.github.io/concepts/visual_slam/cuvslam/index.html",
            "Installed Isaac ROS Visual SLAM package, calibrated sensors, and ROS 2 messages.",
        ),
        guide(
            "Isaac Lab reinforcement learning",
            "Robot learning",
            "Train and evaluate robot policies in parallel simulated environments.",
            "Task config -> vectorized environments -> policy learner -> checkpoints -> evaluation.",
            "1. Select a task/environment config.\n2. Fix observation/action spaces and reward.\n3. Train headless with bounded checkpoints.\n4. Evaluate deterministic episodes before transfer.",
            "Isaac Lab task configs, environments, training launchers",
            '''def validate_policy_episode(observations, actions):
    if len(observations) != len(actions):
        raise ValueError("observation/action length mismatch")
    return {"steps": len(actions), "final_observation": observations[-1]}''',
            "Validates an application's recorded episode structure.",
            "Simulation rewards can hide unsafe behavior. Add hard safety constraints and real-world domain checks before sim-to-real transfer.",
            "https://isaac-sim.github.io/IsaacLab/",
            "Isaac Lab supported Isaac Sim/PyTorch environment and an NVIDIA GPU configuration.",
        ),
        guide(
            "Jetson deployment gate",
            "Edge deployment",
            "Package validated perception/control components for a Jetson target with explicit resource and rollback checks.",
            "Built container/model -> Jetson runtime -> ROS 2 process -> telemetry/health.",
            "1. Pin JetPack, CUDA, TensorRT, and model versions.\n2. Measure CPU/GPU/RAM/power.\n3. Deploy a canary robot/session.\n4. Roll back on latency or thermal threshold failure.",
            "Jetson Orin, JetPack, TensorRT/DeepStream, ROS 2 container",
            '''def deployment_ready(metrics):
    checks = {
        "latency": metrics["p95_ms"] <= 50,
        "temperature": metrics["temperature_c"] < 85,
        "memory": metrics["memory_percent"] < 90,
    }
    return all(checks.values()), checks''',
            "Returns a deployment decision from explicit resource thresholds.",
            "The thresholds are examples, not universal limits. Follow device documentation and robot safety requirements.",
            "https://docs.nvidia.com/jetson/",
            "Supported Jetson target, JetPack, matching container/model build, and measured hardware limits.",
        ),
        guide(
            "Sim-to-real safety gate",
            "Safety and verification",
            "Treat simulation success as evidence, not permission to drive a physical robot.",
            "Simulation episodes -> hardware-in-the-loop -> constrained physical test -> staged autonomy.",
            "1. Record versioned simulation results.\n2. Test in hardware-in-the-loop with physical limits.\n3. Use remote stop and bounded environment.\n4. Increase capability only after review.",
            "Safety state machine, emergency stop, command limits",
            '''def allow_physical_command(sim_passed, human_approved, within_limits):
    if not sim_passed:
        raise RuntimeError("simulation evidence missing")
    if not human_approved:
        raise RuntimeError("human approval required")
    if not within_limits:
        raise RuntimeError("command exceeds tested limits")
    return True''',
            "Allows a command only after simulation evidence, human approval, and tested limits pass.",
            "Do not automate emergency-stop bypass, speed-limit bypass, or physical actuation approval. Follow local robotics safety procedures.",
            "https://docs.isaacsim.omniverse.nvidia.com/latest/",
            "Reviewed simulation evidence, physical test plan, emergency-stop controls, and human operator approval.",
        ),
    )
