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


"""Builds the Brillo platform."""


import argparse
import os

from cli import clicommand
from core import build
from core import util


class Platform(clicommand.Command):
  """Build a Brillo platform."""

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
      spec, target = self.GetSpecAndTarget(args)
    except clicommand.Error as error:
      print(str(error))
      return 1

    platform_dir = util.GetPlatformBuildCache(target)
    try:
      ret = build.BuildPlatform(target, platform_dir, args.extra_make_args)
    except build.BuildUtilityError as e:
      print 'Failed to build platform: {}'.format(e)
      return 1

    if ret:
      print 'Failed to build platform: unknown error code {}'.format(ret)
    else:
      print 'Successfully built platform in {}'.format(platform_dir)
    return ret
