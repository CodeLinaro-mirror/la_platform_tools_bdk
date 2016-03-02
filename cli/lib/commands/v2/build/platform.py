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
from core import util


class Platform(clicommand.Command):
  """Builds a Brillo platform."""

  @staticmethod
  def Args(parser):
    # TODO(http://b/27440580): pull bsp/build_type/etc from an image spec file.
    parser.add_argument('-o', '--out-dir',
                        help='A directory to place build output. Defaults to'
                             ' <platform_source_tree>/out')
    parser.add_argument('bsp', help='The name of the BSP to build.')
    parser.add_argument('build_type', choices=build.BUILD_TYPES,
                        help='Which platform type to build.')
    parser.add_argument('extra_make_args', nargs=argparse.REMAINDER,
                        help='Additional make args (e.g. -j40)')

  def Run(self, args):
    """Runs the platform build.

    Returns:
      0 if successful, an exit code otherwise.
    """
    # TODO(http://b/27441238): allow targeting any downloaded Brillo OS.
    return build.BuildPlatform(args.bsp, args.build_type, util.GetBDKVersion(),
                               args.out_dir, args.extra_make_args)
