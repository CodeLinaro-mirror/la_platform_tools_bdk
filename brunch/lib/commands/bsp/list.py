#
# Copyright (C) 2015 The Android Open Source Project
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.
#
"""List BSPs"""

from bsp import manifest_reader
from bsp import status
from cli import clicommand

class List(clicommand.Command):
  """List available BSPs, and their current installation status."""

  def Generate(self):
    """Generates a list of devices and statuses.

    Returns:
      A list of (short name, long name, status) tuples
    """
    manifest = manifest_reader.Read()

    devices = []

    for device in sorted(manifest):
      install_status = status.CheckDeviceStatus(manifest[device])
      devices.append((device, manifest[device]['device_name'],
                      status.StatusString(install_status)))

    return devices

  def Print(self, devices):
    """Prints a list of devices and statuses.

    Args:
      devices - a list of (short name, long name, status) tuples
    """
    for device_details in devices:
      print '%s - %s - %s' % device_details

  def Run(self, args):
    devices = self.Generate()
    self.Print(devices)
    return 0
