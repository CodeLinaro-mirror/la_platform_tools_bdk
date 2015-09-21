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

import fcntl

"""A module to send hits, saving them if they fail to send.

This module defines three methods, SendHit, SendRetries and SendHitAndRetries.
The first attempts to send a hit, and saves it if it fails. The second
retries sending all previously failed hits (saving them again if they continue
to fail, otherwise removing their saved data). The third combines the two,
sending a hit, and, if it succeeds, trying to send the retries as well.

Example use:

  success = SendHit(hit)

  if not success:
    SendRetries()
"""

import os
import pickle

# TODO(arihc) (b/24410633): Select a cleaner directory once we know where the
# bdk is being installed.
SAVE_DIR = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'data')
SAVE_FILE = os.path.join(SAVE_DIR, "retry.data")

# Ensure the save dir exists (errors if the path is occupied by a non-dir)
if not os.path.isdir(SAVE_DIR):
  os.makedirs(SAVE_DIR)

DELIMITER = '\n\n'


def SendHit(hit):
  """Sends a hit, saving if it fails.

  Threadsafe.

  Args:
    hit: a generalized_ga.Hit object

  Returns:
    True if the Send succeeds, False otherwise.
  """
  result = hit.Send()
  if not result:
    _SaveHit(hit)
  return result


def SendHitAndRetries(hit):
  """Sends a hit, saving if it fails, retrying all others if it succeeds.

  The idea is sending probably fails due to a poor network connection. If this
  send succeeded, then others might too. Threadsafe.

  Args:
    hit: a generalized_ga.Hit object

  Returns:
    True if the Send succeeds, False otherwise.
  """
  result = SendHit(hit)
  if result:
    SendRetries()
  return result


def SendRetries():
  """Retries all previously failed sends.

  If they fail again, they will be re-saved for the *next* time SendRetries
  is called.

  Threadsafe.
  """
  for hit in _GetSavedHits():
    SendHit(hit)


def _SaveHit(hit):
  """(Private) Saves a hit for later sending.

  Serializes the hit and saves it in a batched file in a threadsafe manner.

  Args:
    hit: The generalized_ga.Hit to save.
  """
  with open(SAVE_FILE, 'a') as f:
    fcntl.flock(f, fcntl.LOCK_EX)
    f.write(DELIMITER + pickle.dumps(hit))


def _GetSavedHits():
  """(Private) Gets all saved hits.

  Deserializes all hits in the batched file in a threadsafe manner,
  and removes the batch file (the calling thread is now responsible
  for making sure this data gets sent or gets re-saved).

  Returns:
    A list of restored hit objects.
  """
  hits = []
  # Only need to do anything if a save file exists
  if os.path.isfile(SAVE_FILE):
    with open(SAVE_FILE, 'r+') as f:
      fcntl.flock(f, fcntl.LOCK_EX)
      hits = [pickle.loads(hit) for hit in f.read().split(DELIMITER)[1:]]
      # Truncate is used because one opens the file before locking it.
      # This ensures that another process trying to write to the file doesn't
      # find it deleted out from under them.
      f.truncate(0)
  return hits
