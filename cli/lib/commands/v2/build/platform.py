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


"""Build the Brillo platform."""


import argparse

from cli import clicommand
from core import build
from project import common
from project import project_spec


class Platform(clicommand.Command):
  """Builds a Brillo platform."""

  @staticmethod
  def Args(parser):
    Platform.AddProductArgs(parser)
    parser.add_argument('extra_make_args', nargs=argparse.REMAINDER,
                        help='Additional make args (e.g. -j40)')

  def Run(self, args):
    """Runs the platform build.

    Returns:
      0 if successful, an exit code otherwise.
    """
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
      self.ValidateTarget(target)
    except clicommand.ValidationError as e:
      print e
      return 1

    # TODO(http://b/27441238): allow targeting any downloaded Brillo OS.
    ret = build.BuildPlatform(target, spec.config.cache_dir,
                              args.extra_make_args)
    if ret:
      print 'Failed to build platform (unknown error code {})'.format(ret)
    else:
      print 'Successfully built platform in {}'.format(spec.config.cache_dir)
    return ret
