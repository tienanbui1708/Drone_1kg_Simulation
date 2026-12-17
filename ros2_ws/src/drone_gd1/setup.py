from glob import glob

from setuptools import setup

package_name = "drone_gd1"

setup(
    name=package_name,
    version="0.1.0",
    packages=[package_name],
    data_files=[
        ("share/ament_index/resource_index/packages", ["resource/" + package_name]),
        ("share/" + package_name, ["package.xml"]),
        ("share/" + package_name + "/config", glob("config/*.yaml")),
        ("share/" + package_name + "/launch", glob("launch/*.py")),
    ],
    install_requires=["setuptools"],
    zip_safe=True,
    maintainer="tienanbui1708",
    description="Tarot 650 GD1 mission qua ArduPilot DDS",
    license="MIT",
    entry_points={
        "console_scripts": [
            "mission_node = drone_gd1.mission_node:main",
            "payload_node = drone_gd1.payload_node:main",
            "monitor_node = drone_gd1.monitor_node:main",
            "demo_node = drone_gd1.demo_node:main",
            "giam_sat_mavlink = drone_gd1.giam_sat_mavlink:main",  # drone that: MAVLink qua relay, chi doc
        ],
    },
)
