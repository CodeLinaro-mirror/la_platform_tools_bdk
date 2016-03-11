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


"""Build a System Image."""


import os

from cli import clicommand
from core import image_build
from core import util
from project import common
from project import project_spec


class Image(clicommand.Command):
  """Build a system image for a product."""

  @staticmethod
  def Args(parser):
    Image.AddProductArgs(parser)
    parser.add_argument('-c', '--copy_dir',
                        help='Directory to copy product files from.',
                        default=None)

  def Run(self, args):
    try:
      spec = project_spec.ProjectSpec.from_xml(args.specification)
    except (IOError, common.LoadError) as e:
      print 'Error parsing product spec {}: {}'.format(args.specification, e)
      return 1
    try:
      target = spec.get_target(args.target)
    except KeyError as e:
      print e
      return 1

    try:
      # Technically we don't need to validate the board; the user could have
      # built with it then uninstalled it, and the build is checked elsewhere.
      # We do still need the os downloaded, as it contains necessary tools.
      self.ValidateTarget(target, board=False)
    except clicommand.ValidationError as e:
      print e
      return 1

    try:
      ret = image_build.BuildImage(target, spec.config.cache_dir, args.copy_dir,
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
