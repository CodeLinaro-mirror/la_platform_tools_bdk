#
# Copyright 2015 The Android Open Source Project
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
#
# This file is meant to be called from an auto-generated Makefile in a
# product tree.  The Makefile should look as follows:
#
#  include config.mk
#
#  BDK_PATH := $(HOME)/brillo-embedded
#  PRODUCT_DIR := $(PWD)
#  PRODUCT_OUT := $(PWD)/out
#
#  include $(BDK_PATH)/tools/bdk/build/wrap-product.mk
#
# where config.mk contains a small piece of <product>.mk carved out for
# sharing:
#   PRODUCT_NAME := ledflasher
#   PRODUCT_BRAND := Brillo
#   PRODUCT_DEVICE := dragonboard
#
# See create-shadow-bdk for more details on what this file does.

ifeq ($(BDK_PATH),)
  $(error BDK_PATH not defined in product Makefile)
endif

BDK_BUILD_DIR := $(dir $(abspath $(lastword $(MAKEFILE_LIST))))
include $(BDK_BUILD_DIR)/wrap-common.mk

ifeq ($(PRODUCT_DIR),)
  $(error PRODUCT_DIR not defined in product Makefile)
endif

ifeq ($(PRODUCT_NAME),)
  $(error PRODUCT_NAME not defined in product config.mk)
endif

ifeq ($(PRODUCT_DEVICE),)
  $(error PRODUCT_DEVICE not defined in product config.mk)
endif

ifeq ($(PRODUCT_OUT),)
  $(error PRODUCT_OUT not defined in product config.mk)
endif

PRODUCT_BRAND ?= brillo

# By default, all builds are eng builds.
BUILDTYPE ?= eng
all: $(PRODUCT_NAME)

# Create the shadow BDK in the product out directory. Use a dot path to
# discourage accidental damage.
PRODUCT_BDK := $(PRODUCT_OUT)/.bdk

$(PRODUCT_NAME): $(BDK_PATH)
	@$(R) rm -rf "$(PRODUCT_BDK)" # Cheap to rebuild
	$(call create-shadow-bdk,$(BDK_PATH),$(PRODUCT_BDK))
	$(call inject-product,$(PRODUCT_DIR),$(PRODUCT_BDK),$(PRODUCT_OUT),$(PRODUCT_BRAND),$(PRODUCT_NAME))
	+$(call build-product,$(BDK_PATH),$(PRODUCT_BDK),$(PRODUCT_NAME),$(PRODUCT_DEVICE),$(PRODUCT_OUT),$(BUILDTYPE))

PHONY: $(PRODUCT_NAME)
