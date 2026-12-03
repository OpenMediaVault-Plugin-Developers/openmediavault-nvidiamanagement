<?php
/**
 * This file is part of openmediavault-nvidiamanagement.
 *
 * openmediavault-nvidiamanagement is free software: you can redistribute it
 * and/or modify it under the terms of the GNU General Public License as
 * published by the Free Software Foundation, either version 3 of the
 * License, or any later version.
 *
 * openmediavault-nvidiamanagement is distributed in the hope that it will be
 * useful, but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE. See the GNU General
 * Public License for more details.
 *
 * You should have received a copy of the GNU General Public License along
 * with openmediavault-nvidiamanagement. If not, see
 * <http://www.gnu.org/licenses/>.
 */

class OMVModuleNvidiaManagement extends \OMV\Engine\Module\ServiceAbstract
	implements \OMV\Engine\Notify\IListener, \OMV\Engine\Module\IServiceStatus,
		\OMV\Engine\Module\INotification
{
	/**
	 * Must match the salt state directory srv/salt/omv/deploy/nvidiamanagement.
	 */
	public function getName()
	{
		return "nvidiamanagement";
	}

	public function getDescription()
	{
		return gettext("NVIDIA GPU monitoring and notifications.");
	}

	public function getStatus()
	{
		$db = \OMV\Config\Database::getInstance();
		$object = $db->get("conf.service.nvidiamanagement");
		$systemCtl = new \OMV\System\SystemCtl("nvidiamgmtd");
		return [
			"name" => $this->getName(),
			"title" => gettext("NVIDIA GPU monitor"),
			"enabled" => $object->get("enable"),
			"running" => $systemCtl->isActive()
		];
	}

	/**
	 * System > Notification > Events entry. The daemon queues mail only
	 * while this and email are enabled.
	 */
	public function getNotificationConfig()
	{
		return [[
			"id" => "nvidiamanagement",
			"type" => gettext("Hardware"),
			"title" => gettext("NVIDIA GPU (temperature, errors, driver)")
		]];
	}

	public function bindListeners(\OMV\Engine\Notify\Dispatcher $dispatcher)
	{
		$dispatcher->addListener(OMV_NOTIFY_MODIFY,
			"org.openmediavault.conf.service.nvidiamanagement",
			[$this, "setDirty"]);
		// The notify flag in nvidiamgmtd.json follows the notification
		// settings.
		$dispatcher->addListener(OMV_NOTIFY_MODIFY,
			"org.openmediavault.conf.system.notification.email",
			[$this, "setDirty"]);
		$dispatcher->addListener(OMV_NOTIFY_MODIFY,
			"org.openmediavault.conf.system.notification.notification",
			[$this, "setDirty"]);
	}
}
