# Exposes an immutable snapshot of the printer's configuration status from initialization time,
# with singleton-like copy semantics to avoid costly deep copies when accessing the status.
#
# Intended for use in macros accessing `printer.configfile`. Accessing `printer.configfile`
# causes a deep copy of the configuration status, which can be expensive, notably for
# large configurations, potentially leading to `timer too close` errors.
#
# Macros should instead access `printer.fastconfig` to get the immutable status. The 
# `settings`, `config` and `warnings` keys behave exactly like the keys of
# `printer.configfile`. The `save_config_pending` and `save_config_pending_items` keys
#  are not exposed by `printer.fastconfig`.
#
# Copyright (C) 2025 Tom Glastonbury <t@tg73.net>
#
# This file may be distributed under the terms of the GNU GPLv3 license.

import copy

# A dict subclass (rather than a Mapping) so that webhooks can diff (res.copy())
# and JSON-encode the status like any other get_status() result.
class ImmutablePrinterConfigStatusWrapper(dict):

	def __init__(self, config):
		super().__init__()
		self.name = config.get_name()
		self._printer = config.get_printer()
		self._printer.register_event_handler("klippy:connect",
											self._handle_connect)
		self._initialized = False	

	def _handle_connect(self):
		pconfig = self._printer.lookup_object('configfile')
		eventtime = self._printer.get_reactor().monotonic()
		status = copy.deepcopy(pconfig.get_status(eventtime))
		status.pop('save_config_pending', None)
		status.pop('save_config_pending_items', None)
		dict.update(self, status)
		self._initialized = True
	
	def get_status(self, eventtime=None):
		if not self._initialized:
			raise RuntimeError(f"{self.name}: get_status called before initialization!")
		return self
	
	def __deepcopy__(self, memo):
		if id(self) in memo:
			return memo[id(self)]
		
		memo[id(self)] = self
		return self
	
	def __copy__(self):
		return self
	
	def __repr__(self):
		return f"{self.__class__.__name__}({dict.__repr__(self)})"

	def _readonly(self, *args, **kwargs):
		raise TypeError(f"{self.__class__.__name__} is immutable")

	__setitem__ = __delitem__ = __ior__ = _readonly
	clear = pop = popitem = setdefault = update = _readonly

def load_config(config):
	return ImmutablePrinterConfigStatusWrapper(config)