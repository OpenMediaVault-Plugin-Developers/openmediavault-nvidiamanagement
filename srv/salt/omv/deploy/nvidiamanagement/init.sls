# This file is part of openmediavault-nvidiamanagement.
#
# openmediavault-nvidiamanagement is free software: you can redistribute it
# and/or modify it under the terms of the GNU General Public License as
# published by the Free Software Foundation, either version 3 of the
# License, or any later version.
#
# openmediavault-nvidiamanagement is distributed in the hope that it will be
# useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
# Public License for more details.
#
# You should have received a copy of the GNU General Public License along
# with openmediavault-nvidiamanagement. If not, see
# <http://www.gnu.org/licenses/>.

include:
  - .{{ salt['pillar.get']('deploy_nvidiamanagement', 'default') }}
