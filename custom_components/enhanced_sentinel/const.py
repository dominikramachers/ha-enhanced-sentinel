"""Konstanten für Enhanced Sentinel."""
from __future__ import annotations

DOMAIN = "enhanced_sentinel"

# Optionen (Schlüssel)
CONF_USE_GPS = "use_gps"
CONF_USE_UNIFI = "use_unifi"
CONF_UNIFI_TRACKERS = "unifi_trackers"  # device_tracker-Entitäten der Handys (UniFi)
CONF_AUTO_ARM = "auto_arm"            # automatisch scharf bei Abwesenheit
CONF_ARM_GRACE = "arm_grace"          # Karenzzeit bei Abwesenheit
CONF_EXIT_DELAY = "exit_delay"        # Ausgangsverzögerung
CONF_ENTRY_DELAY = "entry_delay"      # Eingangsverzögerung (Standard)
CONF_OPEN_NOTIFY_DELAY = "open_notify_delay"  # Meldung "offen bei Abwesenheit" nach ...
CONF_ADMIN_ONLY = "admin_only"
CONF_PANEL_PERSONS = "panel_persons"  # person-Entitäten (Nicht-Admins), die das Panel nutzen dürfen
CONF_OUTPUTS = "outputs"              # media_player / siren für Ton bei Alarm

# Standardwerte (Sekunden bzw. Wahrheitswerte)
DEFAULT_USE_GPS = True
DEFAULT_USE_UNIFI = False
DEFAULT_UNIFI_TRACKERS: list[str] = []
DEFAULT_AUTO_ARM = True
DEFAULT_ARM_GRACE = 300   # 5 Minuten
DEFAULT_EXIT_DELAY = 60
DEFAULT_ENTRY_DELAY = 60
DEFAULT_OPEN_NOTIFY_DELAY = 600  # 10 Minuten
DEFAULT_ADMIN_ONLY = False
DEFAULT_PANEL_PERSONS: list[str] = []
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
ROLE_IGNORE = "ignore"        # wird komplett ignoriert
ROLES = (ROLE_ENTRY, ROLE_INSTANT, ROLE_NOTIFY_ONLY, ROLE_IGNORE)
ROLE_DEFAULT = ROLE_ENTRY

# Zustände der Anlage
S_DISARMED = "disarmed"
S_ARMING = "arming"
S_ARMED = "armed_away"
S_PENDING = "pending"
S_TRIGGERED = "triggered"

# Alarmausgabe
TRIGGER_DURATION = 300   # Sekunden, danach Sirene/Ansage aus (Zustand bleibt triggered)
TTS_REPEAT = 30          # Ansage alle x Sekunden wiederholen

# Codes
TOTP_DIGITS = 6
TOTP_PERIOD = 30
PIN_MIN_LEN = 4
PIN_MAX_LEN = 8
MAX_FAILURES = 5         # Fehlversuche bis zur Sperre
LOCK_SECONDS = 300       # Dauer der Sperre

# Ereignis auf dem HA-Bus
EVENT_SENTINEL = "enhanced_sentinel_event"

# Push über Enhanced Notify
NOTIFY_DOMAIN = "enhanced_notify"
NOTIFY_SERVICE = "send"
NOTIFY_CATEGORY = "sicherheit"
PROBLEM_DELAY = 900      # Sekunden "nicht erreichbar" bis zur Meldung

SERVICE_SET_SENSOR = "set_sensor"
SERVICE_DISARM = "disarm"
STORAGE_VERSION = 1
