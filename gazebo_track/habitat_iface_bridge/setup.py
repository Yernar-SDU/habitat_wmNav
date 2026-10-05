from setuptools import setup
package_name = 'habitat_iface_bridge'
setup(name=package_name, version='0.1.0', packages=[package_name],
      data_files=[('share/ament_index/resource_index/packages', ['resource/' + package_name]),
                  ('share/' + package_name, ['package.xml'])],
      install_requires=['setuptools'], zip_safe=True, maintainer='ailab', maintainer_email='maintainer@example.com',
      description='Gazebo -> Habitat topic contract bridge', license='Apache-2.0',
      entry_points={'console_scripts': ['bridge_node = habitat_iface_bridge.bridge_node:main']})
