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

"""The base Hit class for Google Analytics hits.

This file defines a base class for GA data, including a constructor that ensures
the required fields are included. Subclasses for each hit type should define
additional fields as necessary.
"""

import urllib

from tools import bdk_root
from tools import popen

class Hit(object):
  """An abstract class for Analytics hit details.

  Hit serves as a parent class for all types of hits.
  Its fields encompass the values required for all hit types,
  as well as some optional values for all hit types.

  Attributes:
    version: the Analytics Measurement Protocol version being used.
    app_id: the ID of the GA property to send data to.
    app_name: the name of the application.
    user_id: an ID unique to a particular user.
    hit_type: the type of interaction this data represents.
    cds: (optional) a dictionary of { index : value } for custom dimensions.
    cms: (optional) a dictionary of { index : numeric_value } for
         custom metrics.
    popener: (optional) A popen wrapper.
  """

  GA_EVENT_TYPE = 'event'
  GA_TIMING_TYPE = 'timing'

  _GA_ENDPOINT = 'https://ssl.google-analytics.com/collect'

  def __init__(self, meta_data, hit_type,
               custom_dimensions=None, custom_metrics=None,
               popener=None):
    self.version = meta_data.version
    self.app_id = meta_data.app_id
    self.app_name = meta_data.app_name
    self.user_id = meta_data.user_id
    self.hit_type = hit_type
    self.cds = custom_dimensions or {}
    self.cms = custom_metrics or {}
    self.popener = popener or popen.Popener()

  def _GetFields(self):
    """Returns all fields as a list of (param, value) tuples."""
    # TODO(arihc): remove this, support for grandfathered saved data
    if not hasattr(self, 'app_name'):
      self.app_name = 'brunch'

    params = {'v' : self.version,
              'tid' : self.app_id,
              'an' : self.app_name,
              'cid' : self.user_id,
              't' : self.hit_type}
    for i in self.cds:
      params['cd' + str(i)] = self.cds[i]
    for i in self.cms:
      params['cm' + str(i)] = self.cms[i]
    return params

  def Send(self):
    """Sends the described hit to Google Analytics.

    Returns True if the send succeeds, otherwise False.
    """
    params = self._GetFields()
    data = urllib.urlencode(params)
    send_process = self.popener.PopenPiped(['curl',
                                            '--data', data,
                                            self._GA_ENDPOINT])
    (out, err) = send_process.communicate()
    return send_process.returncode == 0
