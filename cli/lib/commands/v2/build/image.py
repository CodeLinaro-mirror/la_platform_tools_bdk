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
  """Build a image for a product."""

  @staticmethod
  def Args(parser):
    Image.AddProductArgs(parser)
    parser.add_argument('--type', choices=['odm', 'system'], default='system',
                        required=False,
                        help='Specifies which image type to build.'
                             '(default: system)')

  def Run(self, args):
    try:
      # Technically we don't need to validate the board; the user could have
      # built with it then uninstalled it, and the build is checked elsewhere.
      # We do still need the os downloaded, as it contains necessary tools.
      spec, target = self.GetSpecAndTarget(args, board=False)
    except clicommand.Error as error:
      print(str(error))
      return 1

    image_build.AddTargetOsPacks(spec, target)

    target_dir = os.path.join(spec.config.cache_dir, '{}.cache'.format(target.name))
    try:
      mountpoint = os.path.join(os.path.sep, args.type)
      uncached = image_build.CreateTargetCache(spec, target, target_dir, mountpoint,
                                               update=True)
    except dependency.Error as e:
      print 'Dependencies unmet for target {}: {}'.format(target.name, e)
      return 1

    try:
      platform_dir = util.GetPlatformBuildCache(target)
      target_image_dir = os.path.join(target_dir, args.type)
      if not os.path.exists(target_image_dir):
        print 'No files were supplied by the target under /{}'.format(args.type)
        return 1
      if args.type == 'odm':
        ret = image_build.BuildOdmImage(target, platform_dir, target_image_dir,
                                        spec.config.output_dir)
      elif args.type == 'system':
        ret = image_build.BuildSystemImage(target, platform_dir, target_image_dir,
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
