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

"""Bdk CLI command classes."""


from core import config
from core import timer
from metrics import send_hits
from metrics.data_types import timing


GENERIC_ERROR = 1


class Command(object):
  @staticmethod
  def Args(parser):
    pass

  @classmethod
  def set_group(cls, grp):
    cls._group = grp

  @classmethod
  def group(cls):
    try:
      return cls._group
    except AttributeError:
      return None

  def __init__(self):
    self._timer = timer.Timer(type(self).__name__)

  def SetMetricsClass(self, class_name):
    """Only necessary if you want to override the default metrics class.

    By default the class will be the command's class name.
    """
    self._timer.name = class_name

  def SetMetricsLabel(self, label):
    """Add an optional label to the metrics being sent by this command."""
    self._timer.label = label

  def RunWithMetrics(self, args):
    user_store = config.UserStore()
    if not user_store.complete():
      user_store.initialize()

    try:
      self._timer.Start()
      result = self.Run(args)
    except Exception:
      result = GENERIC_ERROR
      raise
    finally:
      self._timer.Stop()
      if user_store.metrics_opt_in == '1':
        send_hits.SendHitAndRetries(timing.Timing.FromTimer(self._timer,
                                                            result))

    return result

  def Run(self, args):
    """Called when the command is used.

    Returns:
      0 if successful, an exit code otherwise.
    """
    raise NotImplementedError, 'Run() must be overridden'


class Group(object):

  @staticmethod
  def GroupArgs(parser):
    """Set args that are available for all commands in a group."""
    pass
