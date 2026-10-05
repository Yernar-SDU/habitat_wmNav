import os
from glob import glob
from setuptools import setup
package_name = 'habitatbot_gz'
setup(name=package_name, version='0.1.0', packages=[],
      data_files=[('share/ament_index/resource_index/packages', ['resource/' + package_name]), ('share/' + package_name, ['package.xml']),
                  (os.path.join('share', package_name, 'launch'), glob('launch/*.py')),
                  (os.path.join('share', package_name, 'config'), glob('config/*.yaml'))],
      install_requires=['setuptools'], zip_safe=True, maintainer='ailab', maintainer_email='maintainer@example.com',
      description='HabitatBot Gazebo launch', license='Apache-2.0')
