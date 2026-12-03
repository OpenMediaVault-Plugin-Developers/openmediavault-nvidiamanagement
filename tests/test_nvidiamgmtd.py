"""Unit tests for nvidiamgmtd. No GPU needed.

Run with: python3 -m unittest discover -s tests -v
"""

import importlib.machinery
import importlib.util
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FIXTURES = os.path.join(HERE, "fixtures")
DAEMON = os.path.join(HERE, os.pardir, "usr", "sbin", "nvidiamgmtd")

# Do not drop a __pycache__ into usr/sbin (it would end up in the .deb).
sys.dont_write_bytecode = True
_loader = importlib.machinery.SourceFileLoader("nvidiamgmtd", DAEMON)
_spec = importlib.util.spec_from_loader("nvidiamgmtd", _loader)
nv = importlib.util.module_from_spec(_spec)
_loader.exec_module(nv)


def fixture(name):
    with open(os.path.join(FIXTURES, name), "rb") as f:
        return f.read()


class TextHelpers(unittest.TestCase):
    def test_number(self):
        self.assertEqual(nv.number("43.17 C"), 43.17)
        self.assertEqual(nv.number("70.00 W"), 70)
        self.assertEqual(nv.number("8x"), 8)
        self.assertEqual(nv.number("-7 C"), -7)
        self.assertIsNone(nv.number("N/A"))
        self.assertIsNone(nv.number(None))

    def test_clean_text(self):
        self.assertEqual(nv.clean_text("a\nb\tc\x1b[31m"), "a b c [31m")
        self.assertEqual(len(nv.clean_text("x" * 500)), nv.MAX_TEXT)


class ParseRealDriver620(unittest.TestCase):
    """Captured from an RTX 2000 Ada on driver 620.70.10, idle."""

    def setUp(self):
        self.data = nv.parse_smi(fixture("rtx2000ada-idle-620.xml"))
        self.gpu = self.data["gpus"][0]

    def test_versions_prefer_new_names(self):
        self.assertEqual(self.data["driver"], "620.70.10")
        self.assertEqual(self.data["cuda"], "13.5")

    def test_identity(self):
        self.assertEqual(len(self.data["gpus"]), 1)
        self.assertEqual(self.gpu["name"], "NVIDIA RTX 2000 Ada Generation")
        self.assertEqual(self.gpu["uuid"],
                         "GPU-00000000-1111-2222-3333-444444444444")
        self.assertEqual(self.gpu["bus_id"], "00000000:0F:00.0")
        self.assertEqual(self.gpu["architecture"], "Ada Lovelace")
        self.assertEqual(self.gpu["persistence"], "Enabled")

    def test_readings(self):
        g = self.gpu
        self.assertEqual(g["temperature"]["gpu"], 43.17)
        self.assertEqual(g["temperature"]["limit_margin"], 53)
        self.assertIsNone(g["temperature"]["slowdown"])
        self.assertEqual(g["memory"]["total"], 16380)
        self.assertEqual(g["memory"]["used"], 2)
        self.assertEqual(g["power"]["draw"], 7.85)
        self.assertEqual((g["power"]["min"], g["power"]["max"]), (30, 70))
        self.assertEqual(g["utilization"]["encoder"], 0)
        self.assertEqual(g["fan"], 30)
        self.assertEqual(g["pcie"], {"gen": 1, "gen_max": 3, "gen_card": 4,
                                     "width": 8, "width_max": 8,
                                     "tx_kbs": 488, "rx_kbs": 341})
        self.assertEqual(g["max_clocks"]["memory"], 7001)
        self.assertEqual(g["reasons"], ["gpu_idle"])
        self.assertEqual(g["ecc"], {"current": "Disabled",
                                    "pending": "Disabled"})

    def test_deprecated_values_are_no_reading(self):
        # "Requested functionality has been deprecated" is not a value.
        self.assertIsNone(self.gpu["mig"])
        self.assertEqual(self.gpu["processes"], [])


class ParseSyntheticOldDriver(unittest.TestCase):
    """Synthetic: two GPUs, R535-style tags, processes, N/A fields."""

    def setUp(self):
        self.data = nv.parse_smi(fixture("synthetic-two-gpus-535.xml"))

    def test_old_version_tags(self):
        self.assertEqual(self.data["driver"], "535.183.01")
        self.assertEqual(self.data["cuda"], "12.2")

    def test_two_gpus_in_order(self):
        self.assertEqual([g["index"] for g in self.data["gpus"]], [0, 1])
        self.assertEqual(self.data["gpus"][1]["compute_mode"],
                         "Exclusive_Process")

    def test_throttle_reasons_old_name(self):
        self.assertEqual(self.data["gpus"][0]["reasons"],
                         ["sw_power_cap", "sw_thermal_slowdown"])

    def test_absolute_thresholds(self):
        t = self.data["gpus"][0]["temperature"]
        self.assertEqual((t["gpu"], t["slowdown"], t["shutdown"]),
                         (81, 95, 98))

    def test_processes_and_untrusted_names(self):
        procs = self.data["gpus"][0]["processes"]
        self.assertEqual([p["pid"] for p in procs], [4242, 5151])
        self.assertEqual(procs[0]["memory"], 812)
        # A newline and a tab in a process name become spaces.
        self.assertEqual(procs[1]["name"], "python3 evil name")
        self.assertIsNone(procs[1]["memory"])

    def test_not_supported_is_none(self):
        g = self.data["gpus"][1]
        self.assertIsNone(g["fan"])
        self.assertIsNone(g["serial"])
        self.assertIsNone(g["utilization"]["encoder"])
        self.assertIsNone(g["power"]["draw"])
        self.assertIsNone(g["temperature"]["slowdown"])

    def test_rejects_other_xml(self):
        with self.assertRaises(ValueError):
            nv.parse_smi(b"<html/>")
        with self.assertRaises(ValueError):
            nv.parse_smi(b"not xml")


ID = "0123456789abcdef" * 4


class Containers(unittest.TestCase):
    def test_docker_systemd_driver(self):
        self.assertEqual(
            nv.container_of("0::/system.slice/docker-%s.scope\n" % ID),
            {"runtime": "docker", "id": ID})

    def test_podman_nested(self):
        self.assertEqual(
            nv.container_of("0::/machine.slice/libpod-%s.scope/container\n"
                            % ID), {"runtime": "podman", "id": ID})

    def test_k3s_systemd_and_cgroupfs(self):
        self.assertEqual(nv.container_of(
            "0::/kubepods.slice/kubepods-besteffort.slice/kubepods-"
            "besteffort-pod1234_5678.slice/cri-containerd-%s.scope\n" % ID),
            {"runtime": "kubernetes", "id": ID})
        self.assertEqual(nv.container_of(
            "0::/kubepods/besteffort/pod0f1e2d3c-aaaa-bbbb-cccc-"
            "000000000000/%s\n" % ID), {"runtime": "kubernetes", "id": ID})

    def test_docker_cgroupfs_v1(self):
        text = ("12:cpuset:/docker/%s\n1:name=systemd:/docker/%s\n"
                % (ID, ID))
        self.assertEqual(nv.container_of(text),
                         {"runtime": "docker", "id": ID})

    def test_host_service(self):
        self.assertEqual(
            nv.container_of("0::/system.slice/jellyfin.service\n"),
            {"runtime": "host", "id": "jellyfin.service"})
        self.assertEqual(nv.container_of("0::/init.scope\n"),
                         {"runtime": "host", "id": None})

    def test_lookalikes_are_not_containers(self):
        # Too short, upper case, or not a scope: never a container ID.
        for text in ("0::/system.slice/docker-%s.scope\n" % ID[:63],
                     "0::/system.slice/docker-%s.scope\n" % ID.upper(),
                     "0::/user.slice/docker-%s.scopex\n" % ID,
                     "garbage", ""):
            self.assertEqual(nv.container_of(text)["runtime"], "host", text)

    def test_process_container_reads_proc(self):
        import tempfile
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "42"))
            with open(os.path.join(root, "42", "cgroup"), "w") as f:
                f.write("0::/system.slice/docker-%s.scope\n" % ID)
            self.assertEqual(nv.process_container(42, root)["id"], ID)
            self.assertIsNone(nv.process_container(43, root))
            self.assertIsNone(nv.process_container("../etc", root))


if __name__ == "__main__":
    unittest.main()
