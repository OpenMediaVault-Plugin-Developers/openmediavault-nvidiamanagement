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

{% set config = salt['omv_conf.get']('conf.service.nvidiamanagement') %}
# Mail only while OMV email is on and the "NVIDIA GPU" event is ticked in
# System > Notification > Events (a never-saved event shows unticked).
{% set email_config = salt['omv_conf.get']('conf.system.notification.email') %}
{% set notification = salt['omv_conf.get_by_filter'](
  'conf.system.notification.notification',
  {'operator': 'stringEquals', 'arg0': 'id', 'arg1': 'nvidiamanagement'}) %}
{% set notify = (email_config.enable | to_bool) and
  (notification | length > 0 and notification[0].enable | to_bool) %}
{# Only typed, known values reach the daemon's config. #}
{% set settings = {
  'interval': config.interval | int,
  'tempmargin': config.tempmargin | int,
  'notify': notify,
  'notifytemp': config.notifytemp | to_bool,
  'notifyxid': config.notifyxid | to_bool,
  'notifydriver': config.notifydriver | to_bool,
} %}

configure_nvidiamgmtd:
  file.managed:
    - name: "/etc/nvidiamgmtd/nvidiamgmtd.json"
    - source:
      - salt://{{ tpldir }}/files/etc-nvidiamgmtd-nvidiamgmtd_json.j2
    - template: jinja
    - context:
        settings: {{ settings | json }}
    - makedirs: True
    - user: root
    - group: root
    - mode: '0644'

{% if config.enable | to_bool %}

start_nvidiamgmtd_service:
  service.running:
    - name: nvidiamgmtd
    - enable: True
    - watch:
      - file: configure_nvidiamgmtd

start_nvidiamgmt_notify_path:
  service.running:
    - name: nvidiamgmt-notify.path
    - enable: True

{% else %}

stop_nvidiamgmtd_service:
  service.dead:
    - name: nvidiamgmtd
    - enable: False

stop_nvidiamgmt_notify_path:
  service.dead:
    - name: nvidiamgmt-notify.path
    - enable: False

{% endif %}
