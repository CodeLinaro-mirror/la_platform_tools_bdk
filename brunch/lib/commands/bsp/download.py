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

"""Download BSP"""

from bsp import downloader
from cli import clicommand

class Download(clicommand.Command):
  """Download a BSP.

  The software that you are downloading is the property of the software owner
  and is distributed by the software owner. Google is providing the download
  service as a convenience.
  """

  @staticmethod
  def Args(parser):
    parser.add_argument('device', help="Device to download BSP for.")
    parser.add_argument('-a', '--accept_licenses', action='store_true',
                        help="Auto-accept all licenses")

  def Run(self, args):
    dl = downloader.Downloader()
    if dl.Download(args.device, args.accept_licenses):
      return 0
    return 1
