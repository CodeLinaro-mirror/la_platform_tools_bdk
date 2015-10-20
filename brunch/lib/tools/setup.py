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
"""A script that sets up the BDK. A small early piece of install."""

import sys
import uuid

from core import config
from metrics import send_hits

def SetUp():
  """Sets up necessary pieces of the BDK.

  This is currently designed so that it can be called multiple times
  without causing a failure.
  """
  # Basic folder setup
  send_hits.SetUp()
  user_config = config.UserStore()

  # Get opt in for metrics if it's not set
  if not user_config.metrics_opt_in:
    # Check for opt in
    print ("To help improve the quality of this product, we collect\n"
           "anonymized data on how the BDK is used. You may choose to opt out\n"
           "of this collection now (by choosing 'N' at the below prompt),\n"
           "or at any point in the future by running the following command:\n"
           "    brunch config metrics disable")
    opt_in = None
    while opt_in is None:
      print 'Do you want to help improve the Project Brillo BDK?'
      print '(Y/n) ',
      sys.stdout.flush()
      choice = sys.stdin.readline().strip().upper()
      if not choice or choice == 'Y':
        opt_in = True
      elif choice == 'N':
        opt_in = False
    user_config.metrics_opt_in = opt_in

  # Generate a user id if it's not set
  if not user_config.uid:
    user_config.uid = str(uuid.uuid4())

if __name__ == '__main__':
  SetUp()
