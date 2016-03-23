#
# Copyright (C) 2016 The Android Open Source Project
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


"""Builds a system image."""


import os


from cli import clicommand
from core import image_build
from core import util
from project import dependency
from project import pack
from project import packs


class Image(clicommand.Command):
  """Build a system image for a product."""

  @staticmethod
  def Args(parser):
    Image.AddProductArgs(parser)

  def Run(self, args):
    try:
      # Technically we don't need to validate the board; the user could have
      # built with it then uninstalled it, and the build is checked elsewhere.
      # We do still need the os downloaded, as it contains necessary tools.
      spec, target = self.GetSpecAndTarget(args, board=False)
    except clicommand.Error as error:
      print(str(error))
      return 1

    # Add the target OS packs - which for now are mocked up.
    # Only 'os.core' is supported.
    os_packs = packs.Packs()
    os_packs.namespace = target.os_namespace
    os_core = pack.Pack(os_packs.namespace, 'placeholder')
    os_core.add_provides('os.core')
    os_packs.add_pack(os_core)
    spec.add_packs(os_packs)

    target_dir = os.path.join(spec.config.cache_dir, '{}.cache'.format(target.name))
    try:
      ret = image_build.CreateTargetCache(spec, target, target_dir, update=True)
    except dependency.DependencyError as e:
      print 'Dependencies unmet for target {}: {}'.format(target.name, e)
      return 1

    try:
      platform_dir = os.path.join(spec.config.cache_dir, 'platform')
      # Only pull in /system files into the system.img build.
      target_system_dir = os.path.join(target_dir, 'system')
      if not os.path.exists(target_system_dir):
        target_system_dir = None
      ret = image_build.BuildImage(target, platform_dir, target_system_dir,
                                   spec.config.output_dir)
    except (image_build.Error, util.HostUnsupportedArchError) as e:
      print 'Error building image for target {} at {}: {}'.format(
        target.name, target.origin, e)
      return 1

    if ret:
      print 'Failed to build image (unknown error code {})'.format(ret)
    else:
      print 'Successfully built image in {}'.format(spec.config.output_dir)
    return ret
