"""Konstanten für Enhanced Sentinel."""
from __future__ import annotations

DOMAIN = "enhanced_sentinel"

# Optionen (Schlüssel)
CONF_USE_GPS = "use_gps"
CONF_USE_UNIFI = "use_unifi"
CONF_ARM_GRACE = "arm_grace"          # Karenzzeit bei Abwesenheit
CONF_EXIT_DELAY = "exit_delay"        # Ausgangsverzögerung
CONF_ENTRY_DELAY = "entry_delay"      # Eingangsverzögerung (Standard)
CONF_ADMIN_ONLY = "admin_only"
CONF_OUTPUTS = "outputs"              # media_player / siren für Ton bei Alarm

# Standardwerte (Sekunden bzw. Wahrheitswerte)
DEFAULT_USE_GPS = True
DEFAULT_USE_UNIFI = False
DEFAULT_ARM_GRACE = 300   # 5 Minuten
DEFAULT_EXIT_DELAY = 60
DEFAULT_ENTRY_DELAY = 60
DEFAULT_ADMIN_ONLY = False
DEFAULT_OUTPUTS: list[str] = []

# Beschränkungen
MIN_DELAY = 0
MAX_DELAY = 3600

# Geräteklassen, die automatisch als Sensor erkannt werden
SENSOR_DEVICE_CLASSES = ("door", "window", "opening", "garage_door")

# Rollen der Sensoren
ROLE_ENTRY = "entry"          # mit Eingangsverzögerung
ROLE_INSTANT = "instant"      # löst sofort aus
ROLE_NOTIFY_ONLY = "notify"   # nur Meldung, löst nichts aus
ROLE_DEFAULT = ROLE_ENTRY
