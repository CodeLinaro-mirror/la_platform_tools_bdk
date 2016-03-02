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

"""Brunch build commands."""

from cli import clicommand
from core import util

class BuildGroup(clicommand.Group):
  """Brillo build commands."""

  @staticmethod
  def GroupArgs(parser):
    """See super class."""
    # TODO(b/27435023): Put build output in BDK centric location.
    # TODO(b/27455974): This should be some sort of config option,
    #   not command line.
    parser.add_argument('-o', '--out_dir', default=util.GetBDKPath('out'),
                        help='A directory to place build output. Defaults to '
                             '<platform_source_tree>/out')
