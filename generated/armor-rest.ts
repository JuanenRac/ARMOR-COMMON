// Generated from openapi/armor-server.yaml by tools/generate_rest_types.py. Do not edit.
import type * as Contracts from "./armor-contracts";

export type Accepted = {
  accepted: true;
  /** Only for telemetry and health */
  revision?: number;
  /** Fields this server does not know yet, from a newer node */
  ignored?: string[];
  /** Only for the example reading of a solar device */
  example?: boolean;
};

export type AccountChange = {
  currentPassword: string;
  username?: string;
  newPassword?: string;
};

export type AccountUser = {
  id: string;
  username: string;
  role: "admin" | "operator" | "viewer" | "panel";
};

export type AdminAvailability = {
  available: boolean;
  reason?: string;
  hint?: string;
  console?: boolean;
  /** Whether the admin agent has the authenticator set up, whose one-time code (header X-Armor-Maint-Totp) it then asks for to save the broker rules and to change the two switches of the broker rules; left out by an older agent */
  approval?: "totp" | "not_enrolled";
};

export type AdminFile = {
  id: string;
  path: string;
  format: string;
  description: string;
  units: string[];
  /** Whether the file is there (a file that is not has no content yet) */
  exists: boolean;
  content: string;
  mtime: number;
  /** Only for an env file: its secrets are shown as stars */
  masked?: boolean;
};

export type AdminFileSaved = {
  ok: boolean;
  restarted: boolean;
};

export type AdminFiles = {
  /** The settings files the agent manages, without their content */
  files: {
    id: string;
    path: string;
    format: string;
    description: string;
    units: string[];
    exists: boolean;
    mtime: number;
  }[];
};

export type AdminFirewall = {
  /** The setting admin.field_http; when it is off nothing else is given */
  enabled: boolean;
  /** Whether the rules of the host firewall were loaded on this machine */
  installed?: boolean;
  /** Whether the field network may also reach the server's port over HTTP */
  field_http?: boolean;
  /** totp when the authenticator is set up on the machine (needed to change the switch) */
  approval?: "totp" | "not_enrolled";
};

export type AdminFirewallChanged = {
  ok: boolean;
  state: "on" | "off";
  installed?: boolean;
  field_http?: boolean;
  approval?: "totp" | "not_enrolled";
};

export type AdminLanCaChanged = AdminLanCaStatus & {
  ok: boolean;
  action: "setup" | "renew" | "rotate";
  devices_must_reinstall: boolean;
};

export type AdminLanCaStatus = {
  enabled: boolean;
  installed?: boolean;
  approval?: "totp" | "not_enrolled";
  authority?: {
    days_left?: number;
    sha256?: string;
  } | null;
  certificate?: {
    days_left?: number;
    sha256?: string;
  } | null;
  renew_days?: number;
  expiring?: ("authority" | "certificate")[];
};

export type AdminRelayChanged = {
  ok: boolean;
  relay: "battery-write" | "alarm-state-relay";
  /** The solar node of battery-write; empty for the other switch */
  node?: string;
  state: "on" | "off";
  installed?: boolean;
  battery_write?: string[];
  alarm_state_relay?: boolean;
  approval?: "totp" | "not_enrolled";
};

export type AdminRelays = {
  /** The setting admin.acl_relays; when it is off nothing else is given */
  enabled: boolean;
  /** Whether the broker rules are there */
  installed?: boolean;
  /** The solar nodes whose batteries the server may send writing orders to */
  battery_write?: string[];
  /** Whether the server may publish the signed copy of the alarm states */
  alarm_state_relay?: boolean;
  /** totp when the authenticator is set up on the machine (needed to change a switch) */
  approval?: "totp" | "not_enrolled";
};

export type AdminServices = {
  services: {
    id: string;
    unit: string;
    description: string;
    installed: boolean;
    /** The state systemd reports (active, inactive, failed ...) */
    active: string;
    sub: string;
    enabled: string;
    pid: number;
    since: string;
    paused: boolean;
  }[];
};

/** What the maintenance agent answered, passed on as it is */
export type AgentReply = {
  [key: string]: unknown;
};

export type AiContext = {
  mode: "armed" | "disarmed";
  /** The options of the server that the service follows (both off when absent) */
  options?: {
    /** The setting ai.spatial */
    spatial?: boolean;
    /** The setting ai.learn */
    learn?: boolean;
  };
  nodes: {
    id: string;
    online: boolean;
    targets: number;
    lux: number | null;
    /** Where the radar stands on the floor plan, when the site design places it (absent otherwise) */
    pose?: AiPose;
    /** The tracks the radar counts, in its own frame (x to the right of the radar, y straight ahead of it), in millimetres; absent when the radar reports none or the design cannot place it */
    track_points?: AiTrackPoint[];
  }[];
  cameras: {
    id: string;
    name: string;
    /** Where the camera stands on the floor plan and the way it faces, when the site design places it */
    pose?: AiPose;
    /** The horizontal field of view, when the design gives it */
    fov_deg?: number;
    /** How far the camera sees, when the design gives it */
    range_mm?: number;
  }[];
};

export type AiIgnoreProposalResult = {
  stored: boolean;
  reason?: string;
};

export type AiObservationResult = {
  raised: boolean;
  alarm_id?: string;
  reason?: string;
};

/** A position on the floor plan in millimetres and the direction the device faces, in degrees clockwise from the +y axis of the plan */
export type AiPose = {
  x_mm: number;
  y_mm: number;
  yaw_deg: number;
};

export type AiTrackPoint = {
  x_mm: number;
  y_mm: number;
};

export type Alarm = {
  id: string;
  key: string;
  source: AlarmSource;
  severity: "critical" | "high" | "warning";
  /** A stable code the client translates (intrusion, node_down, camera_down, smoke, water_leak, door_open, tamper, low_battery, device_offline, mode_panel_sync_failed ...) */
  code: string;
  raised_at: string;
  acknowledged_at?: string;
  acknowledged_by?: string;
  cleared_at?: string;
  /** Plain facts a person needs to act on it */
  detail?: {
    [key: string]: string | number | boolean;
  };
  /** A duress disarm; only an administrator sees it */
  silent?: true;
  acknowledged_unverified?: true;
  /** The notice level when the alarm was raised, 10 the most serious; absent on alarms kept from before there were levels */
  level?: number;
  /** A person said it was a false alarm (true) or that it was not (false); absent: nobody said, and the summary of a day infers it from the disarm that ended an intrusion alarm */
  false_alarm?: boolean;
  /** Who said so (an account name) */
  false_alarm_by?: string;
  /** Battery alarms only. The alarm must not call for attention (no sound, voice, pop-up, blinking or red), only a discreet mark: new (a problem not told before, or one that got worse), known (the same problem again) or silenced (the battery was silenced). Absent: announced as any alarm */
  quiet?: "new" | "known" | "silenced";
};

export type AlarmAudioRemoved = {
  removed: boolean;
};

export type AlarmAudioSound = {
  source: AlarmAudioSource;
  bytes: number;
  duration_ms: number;
  sha256: string;
  uploaded_at: string;
  uploaded_by: string;
};

/** The origin of an alarm, as the wall panel names it (the source_type of the alarm; anything else is other) */
export type AlarmAudioSource = "device" | "solar" | "electrical" | "network" | "alarm" | "other";

export type AlarmAudioState = {
  spoken: {
    /** The option alarm_audio.spoken */
    enabled: boolean;
    /** A voice gateway is set up */
    available: boolean;
  };
  custom: {
    /** The option alarm_audio.custom_sounds */
    enabled: boolean;
    /** The most samples one sound may have (ARMOR_ALARM_SOUND_MAX_BYTES) */
    max_bytes: number;
    min_bytes: number;
    sources: AlarmAudioSource[];
    sounds: AlarmAudioSound[];
  };
};

/** The status of the commands sent to the alarm panels */
export type AlarmCommandStatus = {
  /** False unless the server runs with ARMOR_ALARM_COMMANDS=1 */
  enabled: boolean;
  /** The commands sent to a panel that has not answered yet */
  pending: {
    command_id: string;
    node_id: string;
    action: "arm" | "disarm" | "silence";
    mode?: "away" | "stay";
    profile?: string;
    actor: string;
    at: string;
  }[];
  /** What became of the latest commands, the newest first */
  recent: {
    command_id: string;
    node_id: string;
    action: "arm" | "disarm" | "silence";
    mode?: "away" | "stay";
    profile?: string;
    accepted: boolean;
    refusal: "none" | "not_disarmed" | "zones_open" | "not_armed" | "bad_pin" | "locked_out" | "timeout";
    phase?: "disarmed" | "exit_delay" | "armed" | "entry_delay" | "alarm";
    actor: string;
    at: string;
  }[];
};

/** The saved design of the alarm panels; revision 0 and a null document when none has been saved. */
export type AlarmDesign = {
  revision: number;
  updated_at?: string;
  updated_by?: string;
  alarm_design?: {
    [key: string]: unknown;
  } | null;
};

export type AlarmList = {
  active: Alarm[];
  recent: Alarm[];
};

export type AlarmNodes = {
  nodes: {
    node_id: string;
    state: Contracts.Alarm;
    received_at: string;
    stale: boolean;
  }[];
  totals: {
    nodes: number;
    stale: number;
    armed: number;
    sounding: number;
  };
};

export type AlarmSource = {
  type: "node" | "camera" | "device" | "solar" | "electrical" | "network" | "alarm";
  id: string;
};

/** The body of a refused request. Some routes answer a refusal with the bare status text instead (text/plain), which each such response also lists. */
export type ApiError = {
  /** What was wrong, in words */
  error: string;
  /** A stable code when the route has one (for example not_found). The codes that a client acts on are listed in ApiErrorCode, and the ones about a PIN in PinErrorCode; read the code, never the words of "error". */
  code?: ApiErrorCode | string;
  reason?: string;
  /** The service routes, when the answer is busy: who opened the session or sent the order that is in the way (empty when nobody is named) */
  busy_by?: string;
};

/** The stable codes of a refusal (the `code` of ApiError) that a client branches on. One list for every client; the panel of the wall (firmware) carries the PIN ones as constants and a test compares them with this list. A route may answer another code; a client treats an unknown one as a plain failure. */
export type ApiErrorCode = "invalid_request" | "not_found" | "conflict" | "rate_limited" | "forbidden" | "unauthorized" | "out_of_scope" | "remote_policy" | "wrong_password" | "totp_locked" | "totp_setup_required" | "elevation_required" | "admin_required" | "bad_code" | "bad_proof" | "wrong_pin" | "pin_locked" | "pin_not_set" | "pin_required" | "confirmation_required" | "node_offline" | "unknown_node" | "unknown_operation" | "no_image_for_board" | "no_image_in_release" | "wrong_board" | "wrong_node_kind";

export type AppRelease = {
  app: "phone" | "watch";
  /** The application id; the same for both apps */
  package_name: string;
  version_name: string;
  /** A client installs it only when it is higher than its own */
  version_code: number;
  /** Bytes */
  size: number;
  /** Of the file, lower-case hex */
  sha256: string;
  /** SHA-256 of the signing certificates, lower-case hex; a client installs only a file signed with its own */
  cert_sha256: string[];
  /** Uploaded in Studio, or brought by a signed update file */
  source: "upload" | "bundle";
  /** Milliseconds since 1970 */
  added_at: number;
};

export type AppReleases = {
  enabled: boolean;
  /** The largest file that is taken */
  max_bytes: number;
  apps: AppRelease[];
};

/** The arming profiles and the number of them that may be kept */
export type ArmProfiles = {
  revision: number;
  updated_at: string;
  updated_by: string;
  profiles: Contracts.ArmProfile[];
  max: number;
};

/** The arming modes and their state */
export type ArmingModesState = {
  /** The setting alarm.arming_modes */
  enabled: boolean;
  current: "disarmed" | "away" | "home" | "night";
  /** What POST /api/v1/mode accepts besides the legacy armed: disarmed and away while the modes are off */
  available: ("disarmed" | "away" | "home" | "night")[];
  /** The modes that defend nothing at this moment (asking for one is refused unless it is confirmed) */
  unassigned: ("home" | "night")[];
  /** The setting alarm.mode_downgrade_pin is required */
  downgrade_pin_required: boolean;
  /** The setting alarm.mode_panel_sync together with alarm.arming_modes */
  panel_sync_enabled: boolean;
  panel_sync?: PanelSync;
  schedule_enabled: boolean;
  schedule_may_lower: boolean;
  max_schedule: number;
  revision: number;
  updated_at: string;
  updated_by: string;
  modes: Contracts.ArmingModesModes;
  schedule: Contracts.ArmingModesSchedule[];
  panel_map?: unknown;
};

/** One thing that changed. The fields besides id, at and type depend on the type (alert, node, camera, mode, device or alarm); the ones every client reads are named here. */
export type ArmorEvent = {
  id: number;
  at: string;
  type: "alert" | "node" | "camera" | "mode" | "device" | "alarm" | "connection" | "system";
  /** What it is about: a node, a camera, a device or an alarm source */
  subject?: string;
  /** What it was before */
  from?: string | number | boolean | null;
  /** What it is now */
  to?: string | number | boolean | null;
  mode?: "armed" | "disarmed";
  targets?: number;
  /** The code of an alarm, as in the table of alarm codes */
  code?: string;
  severity?: "critical" | "high" | "warning";
  source_type?: string;
  field?: string;
  /** A raised battery alarm that must not be announced (no notification): the same problem again, or a silenced battery. Absent: announced as any alarm. A fault of the battery management system never carries it. An event held back by the notice settings carries silenced too, so that a client that does not know the levels stays quiet */
  quiet?: "known" | "silenced";
  /** The notice level of an alarm, alert, node or camera event that would be told, 10 the most serious */
  level?: number;
  /** Why the server did not tell this event at once: level (under the minimum of the server; a client with a lower minimum of its own may still say it), muted (the device was silenced; no client says it) or grouped (it is part of a summary that follows; no client says it) */
  held?: "level" | "muted" | "grouped";
  /** A summary event only: how many alarms it stands for */
  count?: number;
  /** A summary event only: how many devices they came from */
  devices?: number;
  [key: string]: unknown;
};

export type AuditChainCheck = {
  /** ARMOR_AUDIT_CHAIN is not 0 */
  enabled: boolean;
  ok: boolean;
  checked: number;
  /** Lines that cannot be read (a power cut in the middle of them) */
  torn: number;
  broken?: {
    file: string;
    line: number;
  };
};

export type AuditEntries = {
  entries: {
    at: string;
    action: string;
    outcome: "allowed" | "denied" | "failed";
    actor?: string;
    target?: string;
    detail?: string;
  }[];
};

export type AutoUpdates = {
  settings: AutoUpdatesSettings;
  /** unattended-upgrades is installed */
  package: boolean;
  applied: AutoUpdatesRun[];
  reboot_required: boolean;
  /** why the machine has not rebooted yet - armed, armed_unknown, outside_window, policy_never, busy, rebooting or empty */
  reboot_note: string;
  last_reboot: number;
  health: AutoUpdatesHealth;
  conf_written: boolean;
};

export type AutoUpdatesChange = {
  enabled?: boolean;
  reboot?: "never" | "disarmed";
  window_start?: string;
  window_end?: string;
};

export type AutoUpdatesHealth = {
  checked?: number;
  ok?: boolean;
  restarted?: string[];
  down?: string[];
};

export type AutoUpdatesRun = {
  at: string;
  packages: string[];
  state: "started" | "installed" | "failed";
};

export type AutoUpdatesSettings = {
  enabled: boolean;
  reboot: "never" | "disarmed";
  window_start: string;
  window_end: string;
};

export type Automation = {
  id: string;
  name: string;
  enabled: boolean;
  when_mode: "any" | "armed" | "disarmed";
  trigger: AutomationTrigger;
  actions: AutomationAction[];
  created_at: string;
  /** When it last ran; null when it never did */
  last_run: string | null;
  runs: number;
};

/** What an automation does */
export type AutomationAction = {
  type: "device";
  device_id: string;
  command: "on" | "off" | "toggle";
  /** Switch back after this many seconds */
  for_s?: number;
} | {
  type: "notify";
};

export type AutomationInput = {
  name?: string;
  enabled?: boolean;
  when_mode?: "any" | "armed" | "disarmed";
  trigger?: AutomationTrigger;
  actions?: AutomationAction[];
};

export type AutomationList = {
  automations: Automation[];
};

/** What starts an automation */
export type AutomationTrigger = {
  type: "device";
  device_id: string;
  field: string;
  /** The value to wait for; with op gt or lt, the limit */
  equals: boolean | number;
  /** Numbers only: eq waits for the value, gt for it to go above, lt for it to go below */
  op?: "eq" | "gt" | "lt";
} | {
  type: "alarm";
  severity?: "critical" | "high" | "warning";
  source_type?: "node" | "camera" | "device" | "solar" | "electrical" | "network" | "alarm";
  source_id?: string;
} | {
  type: "mode";
  mode: "armed" | "disarmed";
} | {
  type: "schedule";
  /** Time of day, HH:MM, the clock of the server */
  at: string;
  /** 0 is Sunday; all days when absent */
  days?: number[];
  /** Up to this many minutes either way, repeatable from the seed and the day */
  jitter_min?: number;
  seed?: string;
} | {
  type: "presence";
  /** Fires when the sum of the words of home or away that the phones told the server (option presence.by_user) becomes this one */
  state: "everyone_away" | "someone_home";
};

export type BackupInfo = {
  name: string;
  bytes: number;
  at: string;
};

export type BackupRestoreAccepted = {
  pending: boolean;
  file: string;
  files: number;
  restart_required: boolean;
};

export type BackupRestoreCancelled = {
  pending: boolean;
  cancelled: boolean;
};

export type BackupRestoreRequest = {
  /** The name of the backup, as the list gives it */
  name: string;
  /** Only when the backup was made with another passphrase than the one set now; never kept */
  passphrase?: string;
  confirm: "RESTORE";
};

export type BackupRestoreState = {
  /** ARMOR_BACKUP_RESTORE=1 */
  enabled: boolean;
  pending: {
    file: string;
    at: string;
    by: string;
  } | null;
  last: {
    ok: boolean;
    at: string;
    file: string;
    files?: number;
    copied_to?: string;
    error?: string;
  } | null;
};

export type BackupResult = {
  ok: boolean;
  at: string;
  file?: string;
  bytes?: number;
  files?: number;
  error?: string;
};

export type BackupSettings = {
  schedule: boolean;
  every_h: number;
  keep: number;
  /** An absolute path under /media, /mnt, /run/media or the data directory; empty is the folder backups of the data directory */
  destination: string;
  /** The destination must be on another device than the data */
  require_mount: boolean;
  include_media: boolean;
  max_mb: number;
};

export type BackupSettingsRequest = {
  schedule?: boolean;
  every_h?: number;
  keep?: number;
  destination?: string;
  require_mount?: boolean;
  include_media?: boolean;
  max_mb?: number;
  /** Makes the key for the next backups; never returned or kept */
  passphrase?: string;
};

export type BackupState = {
  /** The option admin.backup */
  enabled: boolean;
  settings: BackupSettings;
  key_set: boolean;
  running: boolean;
  last: BackupResult | null;
  last_verify: BackupResult | null;
  backups: BackupInfo[];
  restore?: BackupRestoreState;
};

export type BackupVerifyRequest = {
  name?: string;
  /** For a backup made under another passphrase than the one the server holds */
  passphrase?: string;
};

export type BatteryArmRequest = {
  node: string;
  port: number;
  /** One of the operations of the catalog */
  op: string;
  /** The values of the operation (see the catalog); for firmware_update, { image_id } from POST /images */
  params?: {
    [key: string]: unknown;
  };
  /** The serial number of the battery, typed by the person (NOSERIAL for a battery that has none) */
  serial: string;
};

export type BatteryBook = {
  batteries: BatteryBookEntry[];
};

export type BatteryBookEntry = {
  serial: string;
  brand?: string;
  model?: string;
  /** in_transit: taken out of a group by a move and not yet put in the other one */
  status: "installed" | "in_service" | "in_transit" | "retired";
  /** true when the serial is a key the owner made up (it starts with SYN-); left out for a real serial */
  synthetic?: boolean;
  node?: string;
  device?: string;
  position?: number;
  cycles?: number;
  health_percent?: number;
  events: BatteryBookEvent[];
};

export type BatteryBookEvent = {
  kind: "installed" | "service_start" | "service_end" | "replaced_by" | "replaces" | "retired" | "reinstated" | "moved" | "note";
  at_ms: number;
  by?: string;
  node?: string;
  device?: string;
  position?: number;
  reason?: string;
  other_serial?: string;
  /** moved: the node the battery came from */
  from_node?: string;
  /** moved: the group the battery came from */
  from_device?: string;
  /** The session the event belongs to */
  session_id?: string;
};

export type BatteryCampaign = {
  id: string;
  node: string;
  port: number;
  device: string;
  state: "active" | "stopped" | "return_cable" | "done" | "cancelled";
  /** The index of the module being worked on */
  current: number;
  stop_reason?: string;
  modules: BatteryCampaignModule[];
  image: {
    board: string;
    version: string;
    sha256: string;
    size: number;
  };
  actor: string;
  created_at: string;
  updated_at: string;
};

export type BatteryCampaignImage = {
  /** The same image kept again, when the server has forgotten it */
  image_id?: string;
};

export type BatteryCampaignList = {
  enabled: boolean;
  campaigns: BatteryCampaign[];
};

export type BatteryCampaignModule = {
  number: number;
  serial: string;
  model: string;
  board: string;
  chip: "older" | "newer" | "unknown" | "tm4c123";
  version?: string;
  version_after?: string;
  status: "pending" | "checking" | "ready" | "updating" | "done" | "failed";
  operation_id?: string;
  /** Why the module is not done: a refusal or a code of the node */
  code?: string;
  /** The battery was left in its bootloader: the same image is tried again */
  resume?: boolean;
};

export type BatteryCampaignRequest = {
  node: string;
  port: number;
  /** The battery of the node whose module list (read from the first battery of the stack) is the campaign */
  device: string;
  image_id: string;
};

export type BatteryExecuteRequest = {
  /** The serial number again; it must be the one typed to arm */
  serial: string;
};

/** One point the battery saved, as the solar_history_result message of the shared contract carries it */
export type BatteryHistoryPoint = {
  item: number;
  /** yy-mm-dd, as the battery prints it */
  date: string;
  /** hh:mm:ss */
  time: string;
  voltage_v: number;
  current_a: number;
  temperature_c: number;
  cell_low_v: number;
  cell_high_v: number;
  soc_percent?: number;
  [key: string]: unknown;
};

export type BatteryHistoryRead = {
  id: string;
  node: string;
  port: number;
  actor: string;
  created_at: string;
  updated_at: string;
  state: "requesting" | "receiving" | "done" | "timeout" | "error";
  from_item?: number;
  max_points?: number;
  /** no_port, not_pylontech, busy, not_allowed, no_answer or disabled, as the node said */
  error?: string;
  /** How often the battery saves a point */
  save_every_s?: number;
  parts: number;
  total?: number;
  points: BatteryHistoryPoint[];
};

export type BatteryHistoryReadList = {
  reads: {
    id: string;
    node: string;
    port: number;
    state: "requesting" | "receiving" | "done" | "timeout" | "error";
    parts: number;
    count: number;
    first?: string;
    last?: string;
    [key: string]: unknown;
  }[];
};

export type BatteryHistoryRequest = {
  node: string;
  port: number;
  /** The first point to read (0 is the oldest the battery keeps); without it the node reads the newest points */
  from_item?: number;
  /** The most points to read; the node never reads more than its own limit */
  max_points?: number;
};

export type BatteryImage = {
  image_id: string;
  size: number;
  crc32: number;
  sha256: string;
  /** The name of the board the image is for, read at offset 0x418 */
  board: string;
  /** Major.minor read at offset 0x400 */
  version: string;
};

export type BatteryNoticeSettings = {
  /** once: battery alarms are discreet and a problem is told only once, again only if it gets worse; classic: as any alarm */
  mode?: "once" | "classic";
  /** A problem that has been over for this long is new if it comes back */
  forget_after_h?: number;
  cell_min_plausible_v?: number;
  cell_max_plausible_v?: number;
};

export type BatteryNotices = {
  settings: BatteryNoticeSettings;
  defaults: BatteryNoticeSettings;
  silenced: {
    id: string;
    since: string;
    by: string;
  }[];
};

export type BatteryOperation = {
  id: string;
  node: string;
  port: number;
  op: string;
  params: {
    [key: string]: unknown;
  };
  actor: string;
  created_at: string;
  updated_at: string;
  stage: "arming" | "armed" | "starting" | "running" | "done" | "rejected" | "expired" | "lost" | "withdrawn";
  summary?: string;
  risk?: "low" | "medium" | "high" | "irreversible";
  atomic?: boolean;
  canonical?: string;
  /** Who the battery says it is */
  battery?: {
    model: string;
    serial: string;
    soft_version: string;
    board: string;
    capacity_ah?: number;
  };
  refusal?: string;
  snapshot_before?: string;
  outcome?: "running" | "ok" | "failed" | "partial" | "retry" | "rejected";
  code?: string;
  steps_done?: number;
  steps_total?: number;
  packets_sent?: number;
  packets_total?: number;
  before?: string;
  after?: string;
  diff?: {
    label: string;
    before: string;
    after: string;
  }[];
  transcript?: string;
  /** When an armed operation stops being executable */
  armed_until?: string;
  /** The operation that puts back what this one changed, when there is one */
  restore?: {
    op: string;
    params: {
      [key: string]: unknown;
    };
  } | null;
  /** How much of a firmware image the node has kept */
  staging?: {
    sent: number;
    total: number;
  };
  writes_started?: boolean;
  image?: {
    id: string;
    board: string;
    version: string;
    sha256: string;
    size: number;
  };
  cancel_requested?: boolean;
};

export type BatteryOperationList = {
  enabled: boolean;
  operations: BatteryOperation[];
};

export type BatteryOpsCatalog = {
  /** False unless the server runs with ARMOR_BATTERY_WRITE=1 */
  enabled: boolean;
  /** The table of ARMOR-COMMON battery_ops.json: ops (id, risk, needs_idle, alarm_ok, atomic, group, params), models, limit_groups, protections, expert_blocked, limits, refusals */
  catalog: {
    [key: string]: unknown;
  };
};

export type BatterySilenceRequest = {
  /** node/device, or node/device/module */
  id: string;
  silenced: boolean;
};

/** A camera as an operator sees it (the password is never shown) */
export type Camera = {
  id: string;
  name: string;
  host: string;
  snapshotUrl: string;
  rtspPath: string;
  previewPath?: string;
  /** split: one stream carrying two lenses, one above the other, shown as two windows */
  layout?: "single" | "split";
  /** Cameras that are the lenses of one body share this identifier */
  group?: string;
  lensName?: string;
  preset?: string;
  /** The lens pans and tilts */
  ptz?: boolean;
  /** The lens zooms */
  zoom?: boolean;
  /** The web page of the camera configurator */
  webUrl?: string;
  fovDeg?: number;
  panRangeDeg?: number;
  tiltRangeDeg?: number;
  rangeM?: number;
  params?: CameraParams;
  onvifPort: number;
  rtspPort: number;
  username: string;
  hasCredentials: boolean;
  liveVideoAvailable: boolean;
};

export type CameraDiscovery = {
  cameras: {
    host: string;
    /** The camera ports that answered (80, 554, 8000, 8080, 8899) */
    ports: number[];
  }[];
  /** The networks that were scanned, as 192.168.0.0/24 */
  scanned: string[];
};

export type CameraInput = {
  id: string;
  name: string;
  host: string;
  username?: string;
  /** Write-only; an empty value keeps the stored one */
  password?: string;
  rtspPath?: string;
  snapshotUrl?: string;
  onvifPort?: number;
  rtspPort?: number;
};

export type CameraList = {
  cameras: Camera[];
};

/** Internal parameters of a camera that the operator noted */
export type CameraParams = {
  wifiSsid?: string;
  ip?: string;
  encoder?: string;
  bitrateKbps?: number;
  resolution?: string;
};

export type CameraStatusList = {
  cameras: {
    id: string;
    status: "unknown" | "online" | "offline";
    since_ms: number | null;
    last_checked_ms: number | null;
    consecutive_failures: number;
  }[];
};

/** A camera as any local viewer sees it (no username, no credentials) */
export type CameraView = {
  id: string;
  name: string;
  host: string;
  snapshotUrl: string;
  rtspPath: string;
  previewPath?: string;
  /** split: one stream carrying two lenses, one above the other, shown as two windows */
  layout?: "single" | "split";
  /** Cameras that are the lenses of one body share this identifier */
  group?: string;
  lensName?: string;
  preset?: string;
  /** The lens pans and tilts */
  ptz?: boolean;
  /** The lens zooms */
  zoom?: boolean;
  /** The web page of the camera configurator */
  webUrl?: string;
  fovDeg?: number;
  panRangeDeg?: number;
  tiltRangeDeg?: number;
  rangeM?: number;
  params?: CameraParams;
  onvifPort: number;
  rtspPort: number;
  hasCredentials: boolean;
  liveVideoAvailable: boolean;
};

export type CameraViewList = {
  cameras: CameraView[];
};

export type CaptureSettings = {
  enabled: boolean;
  photo: boolean;
  photo_count: number;
  photo_interval_s: number;
  video: boolean;
  video_seconds: number;
  cooldown_s: number;
};

export type CaptureSettingsSaved = {
  settings: CaptureSettings;
};

export type CaptureSettingsState = {
  settings: CaptureSettings;
  /** The latest automatic captures */
  recent: {
    camera_id: string;
    at: string;
    photos: number;
    video: boolean;
  }[];
};

export type CommandAccepted = {
  accepted: true;
  command_id: string;
};

export type ConnectionClient = Contracts.ConnectionClient;

export type ConnectionEvent = Contracts.ConnectionEvent;

export type ConnectionList = {
  clients: ConnectionClient[];
};

export type ConnectionState = {
  active: {
    host: string;
    port: number;
    tls: boolean;
    studio_origins: string[];
  };
  /** Whether the server's link to the MQTT broker is encrypted and, when the installation's own authority is pinned, which one (never a path or a key) */
  mqtt_tls?: {
    configured: boolean;
    tls: boolean;
    pinned_ca: boolean;
    ca?: {
      fingerprint256: string;
      subject: string;
      valid_to: string;
    };
  };
  /** What the settings file holds */
  saved: {
    host?: string;
    port?: number;
    studio_port?: number;
  };
  restart_required: boolean;
};

export type ConsoleState = {
  available: boolean;
  enabled: boolean;
  /** Epoch milliseconds, 0 when locked */
  unlocked_until: number;
  /** This session has to send a code of the second factor to unlock (it comes from outside the house and remote.console_second_factor is on) */
  second_factor?: boolean;
};

export type ConsoleUnlocked = {
  unlocked_until: number;
};

export type ContractStatus = {
  /** The version of the contracts this server was checked against */
  server: string;
  nodes: {
    node_id: string;
    family: "radar" | "solar" | "electrical" | "alarm" | "hmi";
    /** The version the node says, or null when it says none or something that is not a version */
    contract: string | null;
    /** older - behind the server (update the firmware); newer - ahead of it; unknown - the node does not say */
    status: "current" | "older" | "newer" | "unknown";
  }[];
  totals: {
    current: number;
    older: number;
    newer: number;
    unknown: number;
  };
};

/** How many things a bulk call touched (the name of the field says which) */
export type Count = {
  acknowledged?: number;
  deleted?: number;
  removed?: number;
};

/** A counting line: its two ends as [x, y] in fractions of the picture from the top left, and optionally the labels it counts (all when absent) */
export type CountLine = {
  id: string;
  a: number[];
  b: number[];
  labels?: string[];
};

export type CountLines = {
  camera_id: string;
  lines: CountLine[];
};

export type CountLinesInput = {
  lines: CountLine[];
};

/** One event of the day in brief: when (seconds from the start of the day) and the identifiers it has. The free text of an event is never here */
export type DailyBrief = {
  t_s: number;
  code?: string;
  zone?: string;
  node?: string;
  sensor?: string;
  severity?: "info" | "low" | "medium" | "high" | "critical";
  watts?: number;
  value?: number;
  duration_s?: number;
  mean_w?: number;
  limit_w?: number;
};

export type DailySummaryBody = {
  schema: "armor-daily-summary/1";
  totals: {
    events: number;
    alarms: number;
    serious_alarms: number;
    false_alarms: number;
  };
  /** Events by type; the counts add up to totals.events */
  by_type: {
    [key: string]: number;
  };
  /** Events by zone, "-" for the events that have none */
  by_zone: {
    [key: string]: number;
  };
  by_hour: number[];
  /** The alarms of a serious severity or code that were not dismissed as false */
  serious_alarms?: DailyBrief[];
  nodes_link_lost?: {
    node: string;
    count: number;
    total_s: number;
  }[];
  outlier_readings?: {
    t_s: number;
    node: string;
    sensor: string;
    value: number;
    median: number;
    score: number;
  }[];
  /** Also mean_w and max_w (null when there is no sample); busiest_hour of the summary is null for a day with no events */
  consumption?: {
    samples: number;
    peaks: DailyBrief[];
  };
};

export type DailySummaryFinding = {
  kind: "hourly_repeat" | "intermittent_sensor" | "intermittent_link" | "recurrent_false_alarm" | "anomalous_consumption";
  /** What the pattern is about: a code and a zone, a node, or a zone */
  subject: {
    code?: string;
    zone?: string;
    node?: string;
  };
  count: number;
  /** The numbers that were compared */
  detail: {
    hours?: number[];
    tolerance_min?: number;
    max_gap_s?: number;
    limit_s?: number;
    minimum?: number;
    window?: number;
    sigma?: number;
    min_ratio?: number;
  };
  /** The events that show the pattern, at most 20 */
  evidence: DailyBrief[];
};

/** The summary of one day (the schema daily_summary of ARMOR-COMMON). A report for a person: it raises no alarm and authorizes nothing, and it carries no secret and no setting of the server. */
export type DailySummaryReport = {
  date: string;
  language: "en" | "es" | "de" | "fr" | "it" | "ja" | "zh" | "pt";
  summary: DailySummaryBody;
  findings: DailySummaryFinding[];
  /** The readable summary in the language asked for, redacted */
  text: string;
  /** The note of the AI provider; present only when the settings of the summary turn it on */
  ai_note?: string;
};

export type DayCellsReset = {
  reset: boolean;
};

export type DeleteMediaRequest = {
  kind: "snapshot" | "recording" | "all";
};

export type DeletePushRegisterRequest = {
  token?: string;
};

export type DeleteStudioTotpRequest = {
  password: string;
};

export type DesignSaved = {
  revision: number;
  updated_at: string;
  updated_by: string;
};

export type DesignVersions = {
  versions: {
    id: string;
    revision: number;
    saved_at: string;
    updated_by: string;
    /** How many of each kind of element that version held */
    counts?: {
      [key: string]: number;
    };
  }[];
};

export type DetectionProfiles = {
  away?: ModeProfile;
  home?: ModeProfile;
  night?: ModeProfile;
  disarmed?: ModeProfile;
};

/** A zone of detection: a polygon of 3 to 12 corners as [x, y] fractions of the picture from the top left, the kind (alert raises an alert, detection is only recorded), the labels it counts (all when empty) and how long an object stays in it before it counts */
export type DetectionZone = {
  id: string;
  name: string;
  points: number[][];
  kind?: "alert" | "detection";
  labels?: string[];
  min_frames?: number;
  min_seconds?: number;
};

export type DetectionZones = {
  camera_id: string;
  zones: DetectionZone[];
  profiles: DetectionProfiles;
};

export type DetectionZonesInput = {
  zones: DetectionZone[];
  profiles?: DetectionProfiles;
};

export type Device = {
  id: string;
  name: string;
  kind: "smoke" | "co" | "gas" | "water_leak" | "panic_button" | "door" | "window" | "motion" | "glass_break" | "vibration" | "climate" | "temperature" | "humidity" | "light_level" | "smart_plug" | "smart_light" | "smart_switch" | "siren" | "lock" | "valve";
  protocol: "wifi" | "bluetooth" | "zigbee" | "zwave" | "thread" | "lora" | "rf433" | "wired" | "other";
  location: string;
  source?: DeviceSource;
  commands?: DeviceCommands;
  expected_interval_s: number;
  risk?: string;
  state: DeviceState;
  online: boolean;
  last_seen: string | null;
  created_at: string;
};

export type DeviceCommandResult = {
  ok: true;
  via: string;
  command: string;
  device: Device;
};

/** How the server switches the device: by MQTT and/or by an address on the local network */
export type DeviceCommands = {
  mqtt?: {
    topic: string;
    on?: string;
    off?: string;
    toggle?: string;
    /** Set the state as soon as the command is sent, for devices that never report back */
    assume_state?: boolean;
  };
  /** URLs on the local network only */
  http?: {
    on?: string;
    off?: string;
    toggle?: string;
  };
};

export type DeviceInput = {
  id?: string;
  name?: string;
  kind?: "smoke" | "co" | "gas" | "water_leak" | "panic_button" | "door" | "window" | "motion" | "glass_break" | "vibration" | "climate" | "temperature" | "humidity" | "light_level" | "smart_plug" | "smart_light" | "smart_switch" | "siren" | "lock" | "valve";
  protocol?: "wifi" | "bluetooth" | "zigbee" | "zwave" | "thread" | "lora" | "rf433" | "wired" | "other";
  location?: string;
  source?: DeviceSource;
  commands?: DeviceCommands;
  /** Seconds of silence after which the device is offline; 0 never */
  expected_interval_s?: number;
};

export type DeviceList = {
  devices: Device[];
  kinds: string[];
  protocols: string[];
};

/** Where the state of a device comes from: push (it reports with the ingest token) or mqtt (a state topic, an optional availability topic and a map from its payload to canonical fields) */
export type DeviceSource = {
  type: "push";
} | {
  type: "mqtt";
  topic: string;
  /** A topic that says online or offline (Zigbee2MQTT, Tasmota, ESPHome) */
  availability_topic?: string;
  map?: {
    field: string;
    /** A dotted path in the payload; $ is the whole payload */
    path: string;
    invert?: boolean;
  }[];
};

/** Canonical fields only; anything else is dropped. Booleans: triggered, open, on, locked, tamper. Numbers: temperature, humidity, battery, brightness, power_w, energy_kwh, lux, rssi, co_ppm. */
export type DeviceState = {
  triggered?: boolean;
  open?: boolean;
  on?: boolean;
  locked?: boolean;
  tamper?: boolean;
  temperature?: number;
  humidity?: number;
  battery?: number;
  brightness?: number;
  power_w?: number;
  energy_kwh?: number;
  lux?: number;
  rssi?: number;
  co_ppm?: number;
};

export type DiagnosticLogAnswer = {
  node_id: string;
  at: string;
  log: string;
  truncated: boolean;
};

export type DiagnosticNodes = {
  scope: "read_only";
  nodes: {
    node_id: string;
    family?: "radar" | "solar" | "electrical" | "alarm" | "hmi";
    firmware?: string;
    status: "ok" | "warning" | "stale" | "unknown";
    /** When the node last delivered a package */
    package_at?: string;
    /** When the node last delivered a log */
    log_at?: string;
  }[];
};

export type DiagnosticPackageAnswer = {
  node_id: string;
  /** When the node delivered it */
  at: string;
  package: Contracts.NodeControlResultDiagnosticsPackage;
};

export type DiagnosticTokenList = {
  tokens: Contracts.DiagnosticTokenInfo[];
};

export type DuressLog = {
  /** Every duress alarm raised since the record began (the entries below are only the latest ones) */
  count: number;
  entries: {
    at: string;
    actor: string;
    /** pin = a disarm, a silence or a battery operation by command, mode_pin = a disarm or a lowering of the mode, voice_pin = a disarm by voice */
    via: "pin" | "mode_pin" | "voice_pin" | "panic_gesture" | "panic_phrase";
    alarm_id?: string;
  }[];
};

/** The saved electrical scheme; revision 0 and a null document when none has been saved. */
export type ElectricalDesign = {
  revision: number;
  updated_at?: string;
  updated_by?: string;
  electrical?: {
    [key: string]: unknown;
  } | null;
};

export type ElectricalDevices = {
  elements: {
    id: string;
    name: string;
    kind: string;
    protocol: string;
    location: string;
    online: boolean;
    last_seen: string | null;
    risk: string;
    on?: boolean;
    power_w?: number;
    voltage_v?: number;
    current_a?: number;
    energy_kwh?: number;
    switchable: boolean;
  }[];
  totals: {
    elements: number;
    online: number;
    on: number;
    power_w: number;
    energy_kwh: number;
  };
};

export type ElectricalEnergy = {
  channels: {
    node: string;
    channel: string;
    days: {
      day: string;
      kwh: number;
      resets: number;
    }[];
  }[];
};

export type ElectricalHistory = {
  node_id: string;
  channel: string;
  minutes: number;
  samples: {
    /** Milliseconds since 1970 */
    t: number;
    voltage_v?: number;
    current_a?: number;
    power_w?: number;
    energy_kwh?: number;
  }[];
};

export type ElectricalReadings = {
  nodes: {
    node_id: string;
    reading: Contracts.Electrical;
    received_at: string;
    stale: boolean;
    /** The channels whose own reading is older than a minute; only given while electrical.set_aside_old_readings is on */
    stale_channels?: string[];
  }[];
  totals: {
    nodes: number;
    channels: number;
    stale: number;
    /** Channels left out of the grid figure because their own reading is old */
    stale_readings?: number;
    grid_w: number | null;
    grid_estimated: boolean;
    grid_kwh: number | null;
    alarms: number;
  };
};

/** The status of the switching commands (what is armed, what was sent and what the node answered) */
export type ElectricalSwitching = {
  /** False unless the server runs with ARMOR_ELECTRICAL_SWITCHING=1 */
  enabled: boolean;
  /** The commands sent to a node that has not answered yet */
  pending: {
    command_id: string;
    node_id: string;
    switch: string;
    action: "arm" | "close_a" | "close_b" | "open" | "acknowledge";
    actor: string;
    at: string;
  }[];
  /** What became of the latest commands, the newest first */
  recent: {
    command_id: string;
    node_id: string;
    switch: string;
    action: "arm" | "close_a" | "close_b" | "open" | "acknowledge";
    accepted: boolean;
    refusal: "none" | "disabled" | "fault" | "not_armed" | "not_confirmed_open" | "unknown_switch" | "bad_token" | "not_supported" | "timeout";
    actor: string;
    at: string;
  }[];
};

export type Elevated = {
  elevated_for_s: number;
};

export type EnergyAlarmSettings = {
  /** A battery under this charge (percent) raises low */
  soc_low: number;
  /** The charge at which the low alarm ends; higher than soc_low */
  soc_ok: number;
  /** The gap between the highest and the lowest cell (millivolts) above which the cells are unbalanced */
  cell_spread_mv: number;
  /** Minutes the gap must last before it raises the alarm (0 - at once) */
  cell_spread_minutes: number;
  battery_temp_high_c: number;
  battery_temp_low_c: number;
  heatsink_high_c: number;
  health_low_percent: number;
  /** Minutes a cell may be balanced by the BMS before solar_cells_balancing_long is raised (120 by default, 0 - never). A server that does not know it leaves it out */
  balancing_minutes?: number;
};

export type EnergyBalance = {
  enabled: boolean;
  settings: EnergyBalanceSettings;
  balance: {
    production_w: number | null;
    /** Production plus grid draw minus battery charge */
    consumption_w: number | null;
    import_w: number | null;
    export_w: number | null;
    battery_charge_w: number | null;
    self_consumption_pct: number | null;
    autarky_pct: number | null;
    /** The load the inverters report, to compare with consumption_w */
    reported_load_w: number | null;
  };
  findings: EnergyBalanceFinding[];
};

export type EnergyBalanceFinding = {
  code: "grid_export_unexpected" | "meter_mismatch" | "consumption_appliance_stopped" | "consumption_standby_high" | "consumption_phase_down";
  key: string;
  source: string;
  detail: {
    [key: string]: number | string;
  };
};

export type EnergyBalanceSettings = {
  /** The installation may feed the grid; off: an export above export_alert_w for hold_s is told */
  allow_export?: boolean;
  export_alert_w?: number;
  hold_s?: number;
  mismatch_pct?: number;
  mismatch_min_w?: number;
  stopped_h?: number;
  /** node/channel of the channels whose history is looked at */
  watch_channels?: string[];
};

export type EnergyBucket = {
  start: string;
  end: string;
  coverage_pct: number;
  sources: number;
  sources_expected: number;
  partial: boolean;
  values: {
    [key: string]: number | null;
  };
};

export type EnergyCheck = {
  groups: string[];
  inverters: string[];
  hours_compared: number;
  group_charge_wh: number;
  inverter_charge_wh: number;
  group_discharge_wh: number;
  inverter_discharge_wh: number;
  verdict: "ok" | "mismatch" | "no_data";
};

export type EnergyCheckAnswer = {
  from: string;
  to: string;
  checks: EnergyCheck[];
  paths: EnergyPathCheck[];
};

export type EnergyHistoryAnswer = {
  kind: "battery" | "inverter" | "grid";
  subject: string;
  step: "1h" | "6h" | "24h" | "7d" | "month";
  basis: {
    [key: string]: "integrated" | "device_counter" | "estimated";
  };
  sources: string[];
  extras: {
    [key: string]: number | null;
  };
  from: string;
  to: string;
  coverage_pct: number;
  partial: boolean;
  totals: {
    [key: string]: number | null;
  };
  buckets: EnergyBucket[];
  previous?: EnergySeries;
};

export type EnergyPathCheck = {
  inverter: string;
  hours_compared: number;
  hours_disagree: number;
};

export type EnergySeries = {
  from: string;
  to: string;
  coverage_pct: number;
  partial: boolean;
  totals: {
    [key: string]: number | null;
  };
  buckets: EnergyBucket[];
};

export type EnergySubject = {
  kind: "battery" | "inverter" | "grid";
  id: string;
  name?: string;
  first_seen: string;
  last_seen: string;
};

export type EnergySubjects = {
  subjects: EnergySubject[];
  retention_years: number;
  max_gap_s: number;
  bytes: number;
};

export type EnergyTopology = {
  groups: EnergyTopologyGroup[];
  inverters: EnergyTopologyInverter[];
};

export type EnergyTopologyChange = {
  effective_from: string;
  saved_at: string;
  saved_by: string;
};

export type EnergyTopologyGroup = {
  id: string;
  name: string;
  /** The inverters this group works with (several: a parallel set) */
  inverters: string[];
  members: EnergyTopologyMember[];
};

export type EnergyTopologyInverter = {
  id: string;
  name: string;
  /** The ways this one machine is heard, the principal first; never added together */
  paths: EnergyTopologyMember[];
  /** The path that answers for a magnitude instead of the first one */
  prefer?: {
    pv?: string;
    load?: string;
    battery?: string;
    grid?: string;
  };
};

export type EnergyTopologyMember = {
  /** node/device, or node/device/module for one module of a battery stack */
  source: string;
  /** The serial number that is followed if the equipment moves; stamped by the server from what is heard when it is not given */
  serial?: string;
};

export type EnergyTopologySource = {
  kind: "battery" | "inverter";
  source: string;
  name?: string;
  serial?: string;
  last_seen: string;
  /** The group or inverter it belongs to; absent when unassigned */
  owner?: string;
};

export type EnergyTopologyUpdate = {
  /** The revision that was read */
  revision: number;
  topology: EnergyTopology;
  /** Since when, in milliseconds since 1970; by default now */
  from?: number;
};

export type EnergyTopologyView = {
  revision: number;
  topology: EnergyTopology;
  effective_from: string | null;
  saved_by: string | null;
  history: EnergyTopologyChange[];
  sources: EnergyTopologySource[];
  warnings: EnergyTopologyWarning[];
};

export type EnergyTopologyWarning = {
  code: "unassigned" | "serial_changed" | "moved" | "silent";
  kind: "battery" | "inverter";
  source: string;
  owner?: string;
  /** The source it was declared at, for moved */
  was?: string;
};

export type EnrolmentCode = {
  code: string;
  expires_at: string;
  origin: string;
  /** SHA-256 of the certificate of the local authority of the LAN, 64 hex characters; null when the server has none to name */
  ca_fingerprint: string | null;
};

export type EnrolmentFacts = {
  origin: string;
  ca_fingerprint: string | null;
};

/** A signed statement of what a file was, with the chain of what was done to it */
export type EvidenceProof = {
  version: 1;
  issued_at: string;
  issuer: "armor-server";
  file: {
    camera: string;
    kind: string;
    name: string;
    bytes: number;
    created_at: string;
    sha256: string;
    protected: boolean;
  };
  /** Every line of the audit trail that touched the file */
  custody: {
    at: string;
    action: string;
    outcome: string;
    actor?: string;
    target?: string;
  }[];
  /** Whether the audit trail reaches back to the moment the file was made; absent in the proofs issued before this was recorded */
  custody_complete?: boolean;
  /** The time of the oldest line of the audit trail that is still kept */
  audit_from?: string | null;
  signature: {
    algorithm: "HMAC-SHA256";
    value: string;
  };
};

export type EvidenceVerdict = {
  /** The signature is ours */
  genuine: boolean;
  /** The file in the library still has the digest the proof states */
  matches: boolean;
  issued_at?: string;
};

/** Says an alarm was a false alarm (true, the default), was not (false), or takes the mark back (null) */
export type FalseAlarmRequest = {
  /** true (the default), false, or null to take the mark back */
  false_alarm?: boolean | null;
};

export type FirmwareProbe = {
  nodes: {
    address: string;
    reachable: boolean;
    node_id?: string;
    version?: string;
    board?: string;
    /** radar, solar, electrical or hmi, from the firmware that says it */
    kind?: string;
  }[];
};

export type FirmwareRelease = {
  kind: "radar" | "solar" | "electrical" | "hmi" | "alarm";
  repo: string;
  version: string;
  bytes: number;
  /** Whether the release carries the checksum of its image */
  checksum: boolean;
};

/** How a firmware job from GitHub is spread over the nodes while the option admin.firmware_rollout is on. The nodes are ordered by a hash of their id and the version, so the same nodes go first for a version and a larger percent only adds nodes. */
export type FirmwareRolloutSettings = {
  /** stable takes the latest release; beta takes the newest release, a pre-release included */
  channel?: "stable" | "beta";
  /** The share of the nodes of a job that take the version now (at least one node); the others are listed as deferred until the job is started again with a larger percent */
  percent?: number;
  /** A node that took the image and did not come back with it is asked to start from its previous slot again */
  rollback?: boolean;
  /** After a node failed, the nodes that were still to come are deferred and not touched */
  halt_on_failure?: boolean;
};

export type FirmwareRolloutState = {
  /** The option admin.firmware_rollout */
  enabled: boolean;
  settings: FirmwareRolloutSettings;
};

export type FirmwareStoreAdded = {
  entry: FirmwareStoreEntry;
  added: boolean;
  archived: string[];
};

export type FirmwareStoreAttempt = {
  at: string;
  ok: boolean;
  version_before?: string;
  version_after?: string;
  to_version?: string;
  error?: string;
};

export type FirmwareStoreAvailable = {
  enabled: boolean;
  versions: FirmwareStoreVersion[];
};

export type FirmwareStoreCheck = {
  enabled: boolean;
  update_available: boolean;
  current?: string;
  latest?: FirmwareStoreVersion;
};

export type FirmwareStoreEntry = {
  /** type:board:version */
  id: string;
  type: "radar" | "solar" | "electrical" | "alarm" | "hmi" | "solar-hmi" | "c6";
  board: string;
  project: string;
  version: string;
  sha256: string;
  size: number;
  /** The Ed25519 signature of the manifest armor-fw/1|project|board|version|sha256 (128 hex digits) */
  signature: string;
  signed: true;
  uploaded_at: string;
  uploaded_by: string;
  source: "upload" | "folder";
  archived_at?: string;
};

export type FirmwareStoreMoved = {
  entry: FirmwareStoreEntry;
  archived: string[];
};

export type FirmwareStoreScan = {
  results: {
    file: string;
    result: "added" | "already_held" | "rejected" | "unchanged";
    id?: string;
    error?: string;
  }[];
};

export type FirmwareStoreState = {
  enabled: boolean;
  keep?: number;
  held?: FirmwareStoreEntry[];
  archived?: FirmwareStoreEntry[];
  /** The last send to each node, by node id */
  attempts?: {
    [key: string]: FirmwareStoreAttempt;
  };
};

export type FirmwareStoreVersion = {
  id: string;
  version: string;
  sha256: string;
  size: number;
  signed: true;
  uploaded_at: string;
  signature?: string;
};

export type FirmwareUpload = {
  id: string;
  name: string;
  bytes: number;
  sha256: string;
};

export type HealthzStatus = {
  ok: boolean;
  service: "armor-server";
  /** Only when ok is false */
  status?: "degraded";
  /** Only for a signed-in caller */
  data_writable?: boolean;
  /** Only for a signed-in caller, with a broker configured */
  broker_connected?: boolean;
};

/** The JSON form of the heat map (the schema heatmap of ARMOR-COMMON): a count per cell of a grid over the scene, positions only; contains_images is always false */
export type HeatmapReport = {
  schema: "armor.vision.heatmap/v1";
  camera_id: string;
  cols: number;
  rows: number;
  accepted_positions: number;
  rejected_positions: number;
  total: number;
  max: number;
  weights: number[][];
  normalized: number[][];
  contains_images: false;
};

export type HistoryPage = {
  events: (ConnectionEvent | SystemEvent | ArmorEvent)[];
  next_before: number | null;
  next_after?: number | null;
};

/** How many events were removed and how many remain */
export type HistoryRemoved = {
  deleted: number;
  remaining: number;
};

export type HistorySummary = {
  total: number;
  oldest_at: string | null;
  newest_at: string | null;
  /** Events per type */
  by_type: {
    alert: number;
    node: number;
    camera: number;
    mode: number;
    device: number;
    alarm: number;
    connection: number;
    system: number;
  };
  last_24h: {
    events: number;
    high_alerts: number;
    node_incidents: number;
    camera_incidents: number;
  };
};

export type IgnoreProposalDecided = {
  camera_id: string;
  decision: "accept" | "reject";
  /** The areas the camera ignores after the decision */
  zones: IgnoreZone[];
};

export type IgnoreProposalDecision = {
  decision: "accept" | "reject";
};

export type IgnoreProposals = {
  proposals: {
    camera_id: string;
    camera_name: string;
    zones: IgnoreZone[];
  }[];
};

/** A rectangle as fractions of the picture, from the top left */
export type IgnoreZone = {
  x: number;
  y: number;
  w: number;
  h: number;
};

export type IgnoreZones = {
  camera_id: string;
  zones: IgnoreZone[];
};

export type IgnoreZonesInput = {
  zones: IgnoreZone[];
};

/** The record of one incident, signed by the server */
export type IncidentExport = {
  version: 1;
  issued_at: string;
  issuer: "armor-server";
  window: {
    from: string;
    to: string;
  };
  /** The events of the history inside the window, oldest first (at most 5000) */
  events: {
    [key: string]: unknown;
  }[];
  /** The lines of the audit trail inside the window, oldest first (at most 5000) */
  audit: {
    [key: string]: unknown;
  }[];
  /** The evidence files made inside the window (at most 200); a file bigger than 512 MB is listed without its digest */
  files: {
    camera: string;
    kind: string;
    name: string;
    bytes: number;
    created_at: string;
    sha256: string | null;
    protected: boolean;
  }[];
  truncated: {
    events: boolean;
    audit: boolean;
    files: boolean;
  };
  /** Whether the audit trail still reaches back to the start of the window */
  audit_complete: boolean;
  signature: {
    algorithm: "HMAC-SHA256";
    value: string;
  };
};

export type IncidentVerdict = {
  genuine: boolean;
  files_match: boolean;
  issued_at?: string;
};

export type IngestLog = {
  topics: {
    topic: string;
    accepted: number;
    rejected: number;
    ignored_fields?: number;
    last_ok_at?: string | null;
    last_error?: string | null;
    last_error_at?: string | null;
    last_payload?: string | null;
  }[];
};

export type IngestRecording = {
  enabled: boolean;
  file: string;
  bytes: number;
  files: number;
  max_bytes: number;
  max_files: number;
  lines: number;
  /** Lines written for a message that was taken, since the server started */
  accepted: number;
  /** Lines written for a message that was refused, since the server started */
  rejected: number;
  skipped: number;
  rotations: number;
  since: string | null;
  /** The files that exist, newest first (index 0 is the one being written) */
  file_list: IngestRecordingFile[];
};

export type IngestRecordingChange = {
  enabled: boolean;
};

export type IngestRecordingFile = {
  index: number;
  name: string;
  bytes: number;
};

export type InstallationBundle = {
  format: "armor-installation";
  version: number;
  exported_at: string;
  exported_by: string;
  parts: {
    [key: string]: unknown;
  };
};

/** What importing an installation file did, by part (cameras, site, rules, automations, devices, solar_devices, energy_alarms, users...) */
export type InstallationReport = {
  /** For each part that was applied: what happened to it, in words */
  applied: {
    [key: string]: string;
  };
  /** For each part that was left out: why */
  skipped: {
    [key: string]: string;
  };
  /** For each part that did not check out: the reason (nothing of it was applied) */
  failed: {
    [key: string]: string;
  };
  cameras_need_credentials: string[];
  /** true when the request asked for a dry run: the lines say what would be done, and nothing was changed */
  dry_run?: boolean;
};

/** A background job and how far it got */
export type Job = {
  id: string;
  state?: string;
  [key: string]: unknown;
};

export type JobStarted = {
  id: string;
};

export type LineCount = {
  to_left: number;
  to_right: number;
};

export type LoadShedding = {
  /** The option electrical.load_shedding */
  enabled: boolean;
  settings: LoadSheddingSettings;
  /** The devices switched off by this module and not yet switched on again */
  shed: string[];
  grid_w: number | null;
  log: LoadSheddingLogEntry[];
};

export type LoadSheddingLogEntry = {
  at: string;
  action: "shed" | "restore" | "refused" | "failed" | "released";
  device: string;
  grid_w: number | null;
  detail?: string;
};

export type LoadSheddingSettings = {
  /** Shed above this grid draw, in watts */
  limit_w?: number;
  /** Switch on again below this draw; at least 100 W under limit_w */
  restore_w?: number;
  /** How long the draw must stay beyond a limit before anything is done */
  hold_s?: number;
  /** The least time between two actions */
  step_s?: number;
  /** The ids of the devices that may be shed, the first is the first to be shed */
  loads?: string[];
};

export type MachineUpdatePreview = {
  project: string;
  installed?: boolean;
  local_version?: string | null;
  github_version?: string | null;
  state?: string;
  update_available: boolean;
  signature_policy?: "require";
  /** Good once, for expires_in_s seconds; present only when an update is available */
  plan_id?: string;
  expires_in_s?: number;
};

export type MachineUpdateState = {
  /** On here and on the helper */
  enabled: boolean;
  available?: boolean;
  /** Always true: only a signed release is put in place */
  require_signed?: boolean;
  projects?: string[];
  /** Why it is not on: switched_off, not_configured, agent_switched_off, not_answering or refused */
  reason?: string;
};

export type MaintenanceArmed = {
  armed: boolean;
};

export type MaintenanceStaging = {
  enabled: boolean;
  /** studio when an administrator chose it here, env when the setting file of the agent decides */
  source: "studio" | "env";
  /** How long the new server may take to answer before it is given up on */
  wait_s: number;
};

export type MaintenanceStagingChange = {
  enabled: boolean;
};

export type MediaDigest = {
  sha256: string;
};

export type MediaItem = {
  id: string;
  cameraId: string;
  kind: "snapshot" | "recording";
  file: string;
  createdAt: string;
  bytes: number;
  protected: boolean;
};

export type MediaItemResult = {
  item: MediaItem;
};

export type MediaList = {
  items: MediaItem[];
  activeCameraIds: string[];
};

/** What one arming mode does with the zones of a camera: the zones it watches, how sensitive the detection is and whether it is told to the people the alarms go to */
export type ModeProfile = {
  watch: string[];
  sensitivity?: "low" | "normal" | "high";
  notify?: boolean;
};

export type MqttAccountCreated = {
  ok: boolean;
  user: string;
  /** Shown once */
  password: string;
};

export type MqttAccounts = {
  accounts: {
    user: string;
    /** The kind of identity (field-node, solar-node, electrical-node, network-node, alarm-node, alarm, device, bridge) or other */
    role: string;
    name: string;
    /** Whether Studio may remove it */
    manageable: boolean;
    /** What it may read and write, as the access list words it */
    topics: string[];
  }[];
};

export type NetworkAccepted = {
  accepted: true;
  /** The orders waiting for the node that reported */
  commands: unknown;
};

/** An order for a network node and how far it got */
export type NetworkCommand = {
  id: string;
  status?: "queued" | "sent" | "done" | "expired";
  type?: "scan_now" | "ping" | "traceroute" | "wake" | "ports" | "http" | "inspect";
  node_id?: string;
  by?: string;
  created_at?: string;
  sent_at?: string;
  /** What the node did with it (ok, finished_ms, output, ports, latency_ms) */
  result?: {
    [key: string]: unknown;
  };
  [key: string]: unknown;
};

export type NetworkCommandList = {
  commands: NetworkCommand[];
};

/** The saved network map; revision 0 and a null document when none has been saved. */
export type NetworkDesign = {
  revision: number;
  updated_at?: string;
  updated_by?: string;
  network?: {
    [key: string]: unknown;
  } | null;
};

export type NetworkDeviceLogin = {
  id: string;
  login: {
    /** Who the stored login is for, never the password */
    user: string;
  };
};

export type NetworkDeviceNote = {
  id: string;
  note: string;
};

export type NetworkHistory = {
  node_id: string;
  minutes: number;
  samples: {
    t: number;
    state: string;
    latency_ms?: number;
    loss_percent?: number;
    rx_bps?: number;
    tx_bps?: number;
  }[];
};

export type NetworkOverview = {
  nodes: {
    node_id: string;
    received_at: string;
    stale: boolean;
    /** The version of the network contract the node says it speaks (1 when it says nothing) */
    contract: number;
    /** Whether that version is older than the one the server speaks */
    outdated: boolean;
    /** The interface the node watches, as the network message has it */
    interface: Contracts.NetworkInterface;
    /** The state of the internet, as the network message has it */
    internet: Contracts.NetworkInternet;
    /** The last sweep */
    scan?: Contracts.NetworkScan;
    /** What the internet sees of the connection */
    public?: Contracts.NetworkPublic;
    devices: (Contracts.NetworkDevice & {
      note?: {
        name?: string;
        notes?: string;
        trusted?: boolean;
        kind?: "router" | "computer" | "phone" | "tv" | "printer" | "camera" | "iot" | "server" | "nas" | "network" | "unknown";
        /** Left out of the list */
        hidden?: boolean;
        /** Tell me the next time it comes onto the network */
        watch?: boolean;
        updated_at: string;
      };
      /** The user of the login kept for its web administration (never the password) */
      login?: {
        user: string;
      };
    })[];
    /** How many devices an operator hid */
    hidden: number;
  }[];
  totals: {
    nodes: number;
    stale: number;
    devices: number;
    online: number;
    unknown: number;
    internet: "up" | "degraded" | "down" | "lan_down" | "unknown" | null | null;
  };
  events: {
    id: string;
    kind: "new_device" | "device_online" | "device_offline" | "ip_changed" | "arp_conflict" | "port_opened" | "port_closed" | "internet_down" | "internet_up" | "gateway_down" | "gateway_up" | "risky_port" | "rogue_dhcp";
    at_ms: number;
    node_id: string;
    device_id?: string;
    port?: number;
    outage_s?: number;
    server?: string;
    recommendation?: string;
    detail?: string;
  }[];
  outages: {
    node_id: string;
    kind: "internet" | "gateway";
    started_ms: number;
    ended_ms: number;
    duration_s: number;
  }[];
};

export type NewUser = {
  username: string;
  /** 12 characters or more when the server is reachable from the network */
  password: string;
  /** An administrator also manages users; viewer only reads; panel is the account of a wall screen */
  role?: "admin" | "operator" | "viewer" | "panel";
};

export type NodeControlAllRequest = {
  operation: "restart" | "pause" | "resume" | "standby" | "identify" | "diagnostics" | "maintenance_on" | "maintenance_off";
  /** rolling is only for a restart: one after another, thirty seconds apart, the alarm panel last */
  mode: "now" | "rolling";
  /** The word of the operation, typed by the person; required for restart, pause and standby */
  confirm?: "RESTART" | "PAUSE" | "STANDBY";
  /** As for one node */
  duration_s?: number;
};

export type NodeControlLine = {
  node_id: string;
  family: "radar" | "solar" | "electrical" | "alarm" | "hmi";
  /** pending: waiting for the node to arm; armed: it gave its token; sent: the order was sent; acknowledged: it said it is restarting; applied: it did what was asked (see state); offline: it stopped reporting; back: it reports again; refused, no_answer and not_back: it did not */
  stage: "pending" | "armed" | "sent" | "acknowledged" | "applied" | "offline" | "back" | "refused" | "no_answer" | "not_back";
  /** After an applied order: the state of the node */
  state?: "running" | "paused" | "standby";
  maintenance?: boolean;
  /** The reason the node gave when it refused (busy_update, busy_upload, busy_slot_copy, busy_battery, busy_guarding, rate_limited, already_in_state ...) */
  refusal?: string;
  /** Its place in a rolling restart */
  slot?: number;
  /** What the node said: seconds until it goes */
  restart_in_s?: number;
  /** Seconds left of the pause, identify or maintenance window */
  until_s?: number;
  firmware_before?: string;
  firmware_after?: string;
  acknowledged_at?: string;
  applied_at?: string;
  offline_at?: string;
  back_at?: string;
  /** Seconds from the order to the first report after the restart */
  back_after_s?: number;
  /** After a diagnostics order, the snapshot the node gave */
  diagnostics?: {
    firmware: string;
    uptime_s: number;
    reset_reason: string;
    heap_free: number;
    heap_min: number;
    psram_free?: number;
    stack_min_free?: number;
    rssi?: number;
    mqtt_connected: boolean;
    state: "running" | "paused" | "standby";
    maintenance: boolean;
  };
};

export type NodeControlList = {
  operations: NodeControlOperation[];
};

export type NodeControlOperation = {
  id: string;
  scope: "node" | "all";
  operation: "restart" | "pause" | "resume" | "standby" | "identify" | "diagnostics" | "maintenance_on" | "maintenance_off";
  mode: "now" | "rolling";
  duration_s?: number;
  actor: string;
  /** Where the order came from (local, vpn or remote), as the server saw it */
  origin?: string;
  created_at: string;
  updated_at: string;
  /** done: every node has answered or has failed to */
  state: "arming" | "running" | "done";
  nodes: NodeControlLine[];
};

export type NodeControlRequest = {
  operation: "restart" | "pause" | "resume" | "standby" | "identify" | "diagnostics" | "maintenance_on" | "maintenance_off";
  /** The name of the node, typed again by the person; required for restart, pause and standby */
  confirm?: string;
  /** Only for pause (60..3600, default 3600), identify (5..300, default 30) and maintenance_on (60..28800, default 3600) */
  duration_s?: number;
  /** Only for diagnostics, one node at a time: ask for the diagnostic package (memory, tasks, why the node last started, versions, the allowed part of its settings, the core dump summary, the newest log - never a secret) or for the log alone; the node delivers one at most every fifteen seconds and the server keeps the latest of each (GET /api/v1/nodes/{id}/diagnostics) */
  detail?: "package" | "log";
};

export type NodeDiagnostics = {
  node_id: string;
  package?: StoredDiagnostic;
  log?: StoredDiagnostic;
};

/** One node with the history of its memory and signal (up to 120 reports) and the log of its restarts, newest first */
export type NodeHealthDetail = NodeHealthEntry & {
  samples: {
    at: number;
    heap_free: number;
    heap_min: number;
    heap_internal_free?: number;
    heap_internal_largest?: number;
    rssi_dbm?: number;
    link_up: boolean;
    uptime_s: number;
    broker_reconnects: number;
  }[];
  restarts: NodeHealthRestart[];
};

/** The latest health report of one node, with what the server makes of it */
export type NodeHealthEntry = {
  node_id: string;
  family: "radar" | "solar" | "electrical" | "alarm" | "hmi";
  firmware: string;
  board?: string;
  report: Contracts.NodeHealth;
  received_at: string;
  /** No report for a few minutes - what is shown is the last one */
  stale: boolean;
  status: "ok" | "warning" | "stale";
  warnings: {
    code: "node_low_memory" | "node_frequent_resets" | "node_link_flapping" | "node_weak_signal" | "node_sensor_bluetooth_open" | "node_radar_masked" | "node_sensor_lost" | "node_wifi_jam";
    detail: {
      [key: string]: string | number | boolean;
    };
  }[];
  restarts_24h: number;
  last_restart?: NodeHealthRestart;
  /** What remote control has done to the node, and its planned-maintenance window; absent while nothing is known */
  control?: {
    state: "running" | "paused" | "standby";
    maintenance: boolean;
    since_ms?: number;
    by?: string;
    until_s?: number;
    maintenance_until_s?: number;
    window?: {
      source: "node" | "operator" | "both";
      reason: "restart" | "pause" | "standby" | "update" | "upload" | "operator";
      remaining_s: number;
      requested_by?: string;
    };
    /** Who knows: the node's own report, or what the server remembers of the orders it gave */
    source: "node" | "server";
  };
};

export type NodeHealthList = {
  nodes: NodeHealthEntry[];
  /** Nodes the server knows that have not reported their health yet */
  waiting: {
    node_id: string;
    family: "radar" | "solar" | "electrical" | "alarm" | "hmi";
  }[];
  totals: {
    nodes: number;
    stale: number;
    with_warnings: number;
  };
  /** The levels the server judges by, so a console can say what low means */
  levels: {
    low_heap_b: number;
    low_heap_clear_b: number;
    low_internal_b?: number;
    low_internal_clear_b?: number;
    low_block_b?: number;
    restarts_per_day: number;
    abnormal_window_min: number;
    flap_reconnects: number;
    flap_window_min: number;
    weak_signal_dbm: number;
    weak_signal_reports: number;
    silent_after_s: number;
  };
};

export type NodeHealthRestart = {
  at: string;
  reason: string;
  /** A restart nobody asked for */
  abnormal: boolean;
  uptime_before_s?: number;
  boot?: Contracts.NodeHealthBoot;
};

export type NodeMaintenanceList = {
  windows: NodeMaintenanceWindow[];
};

/** A planned-maintenance window the server holds for a node (the retained `node_maintenance` message of the shared contract, or the operator window of maintenance_on). While it is active the node-offline alert and the tamper inference are held back, but a window the node announced is bounded by the server (10 minutes unless set) and ends as `maintenance_expired` in the history if the node does not return. */
export type NodeMaintenanceWindow = {
  node_id: string;
  source: "node" | "operator" | "both";
  reason: "restart" | "pause" | "standby" | "update" | "upload" | "operator";
  active: boolean;
  /** Seconds left before the window ends or is cut by the server bound */
  expires_in_s?: number;
  requested_by?: string;
};

export type NodePanel = {
  id: string;
  address: string;
  scheme: "http" | "https";
  port: number;
  fingerprint?: string;
  label?: string;
};

export type NodePanelFingerprint = {
  fingerprint: string;
  trusted: boolean;
  previous: string | null;
  changed: boolean;
};

export type NodePanelList = {
  panels: NodePanel[];
};

export type NodePanelTicket = {
  /** The address to open: the origin of the panels and /enter/ with the ticket; it is good for one use and the seconds of expires_in_s */
  url: string;
  /** The origin the panels are served from (scheme, host and port) */
  origin: string;
  /** How many seconds the ticket can still be exchanged */
  expires_in_s: number;
};

export type NodeProvisioned = {
  ok: boolean;
  /** False when the panel of the node could not be written to */
  written: boolean;
  why: string;
  /** What to type by hand when written is false */
  broker: {
    uri: string;
    username: string;
    password: string;
  };
};

export type NodeSettings = {
  ok: boolean;
  written: boolean;
  why: string;
  login_limit_per_minute?: number;
};

export type NodeToken = {
  node_id: string;
  token: string;
  strict: boolean;
  /** The key this node checks the signature of the critical commands with (HMAC-SHA256 of node| and its id under the master key of the server); only while the option commands.require_sig or commands.sign_node_orders is on. Given once to the node; never cached. */
  command_key?: string;
};

export type NoticeMine = {
  /** Your own minimum, null when you follow the server */
  min_level: number | null;
  server_min_level: number;
  effective_min_level: number;
};

export type NoticeSettings = {
  /** Notices under this level are not sent to the phones or the other places (critical alarms, duress, panic and escalations always are) */
  min_level: number;
  /** Repeated alarms of this many seconds are told as one summary (0: each on its own) */
  group_window_s: number;
  /** Only alarms up to this level are grouped */
  group_max_level: number;
  /** The levels an administrator changed, by alarm code, by message kind (alert.raised) or network_port_opened.high for a risky port */
  levels: {
    [key: string]: number;
  };
  /** The level of each of those without any change */
  defaults: {
    [key: string]: number;
  };
  mine: NoticeMine;
};

export type NotificationChannels = {
  /** Whether the signed webhook is set up */
  webhook: boolean;
  /** Whether the MQTT output is connected */
  mqtt: boolean;
  telegram: boolean;
  homeassistant: boolean;
  ntfy?: boolean;
  language: string;
  /** What each place the alarms went to has come to since the server started, by place (webhook, telegram, homeassistant, ntfy); a place that has been sent nothing is not listed. No message and no address is in it. */
  metrics?: {
    [key: string]: {
      /** Messages taken by the place */
      delivered: number;
      /** Messages that never arrived after the retries */
      failed: number;
      /** Messages thrown out of a full queue */
      dropped: number;
      /** Messages waiting now */
      queued: number;
      last_delivered_at?: string;
      last_failure_at?: string;
      /** Why the last one failed (an HTTP status or a kind of network error), at most 80 characters */
      last_failure?: string;
    };
  };
};

export type NotificationTest = {
  results: {
    channel: string;
    ok: boolean;
    detail?: string;
  }[];
};

export type Ok = {
  ok: boolean;
};

export type OperatorSessionOpened = {
  expiresAt: string;
};

export type PanelBatteryArmRequest = {
  node: string;
  port: number;
  /** The serial number of the battery, typed by the person */
  serial: string;
  /** The PIN of the account of the screen */
  pin: string;
  /** May be left out (clear_stats); nothing else is taken */
  op?: "clear_stats" | "fault_clear";
};

export type PanelBatteryExecuteRequest = {
  serial: string;
  pin: string;
};

export type PanelBatteryOperation = {
  id: string;
  node: string;
  port: number;
  op: "clear_stats" | "fault_clear";
  stage: "arming" | "armed" | "starting" | "running" | "done" | "rejected" | "expired" | "lost" | "withdrawn";
  risk?: "low" | "medium" | "high" | "irreversible";
  summary?: string;
  battery?: {
    [key: string]: unknown;
  };
  refusal?: string;
  outcome?: string;
  code?: string;
  armed_until?: string;
};

export type PanelFirmware = {
  enabled: boolean;
  update_available: boolean;
  latest?: {
    version: string;
    size: number;
    sha256: string;
    /** Of the manifest armor-fw/1|project|board|version|sha256 with the key of the releases */
    signature: string;
  };
};

/** The `solar_service_command` a wall screen built (kind, timestamp_ms and by are read and left out; the account that signed in is the one written in the audit trail) */
export type PanelServiceCommand = {
  kind?: "solar_service_command";
  node_id: string;
  timestamp_ms?: number;
  /** The screen makes one for each order; one that was taken before is not sent again */
  command_id?: string;
  by?: string;
  device: string;
  op: "start" | "step" | "answer" | "extend" | "close" | "cancel";
  session_id?: string;
  case?: "short" | "long" | "swap" | "add" | "move_out" | "move_in";
  link_session_id?: string;
  expected_minutes?: number;
  battery?: ServiceBattery;
  position?: number;
  bridge?: boolean;
  origin?: "screen";
  to?: "group_off" | "removed" | "rewired" | "group_on" | "verifying";
  answer?: "keep_waiting" | "leave_retired" | "new_battery" | "missing_battery" | "accept_voltage" | "check_cable";
  serial?: string;
  serial_source?: "qr";
  add_minutes?: number;
  reason?: string;
};

export type PanelSilenceReply = {
  id: string;
  silenced: boolean;
};

export type PanelSilenceRequest = {
  /** node/device, or node/device/module */
  id: string;
  silenced: boolean;
  /** The PIN of the account of the screen */
  pin: string;
};

export type PanelSolar = {
  devices: PanelSolarDevice[];
  /** Devices beyond the first 32 */
  omitted: number;
  totals: PanelSolarTotals;
  battery_ops: {
    enabled: boolean;
    /** This account may order it (and has a PIN) */
    may: boolean;
    operations: ("clear_stats" | "fault_clear")[];
    /** When may is false, what is missing, so that a screen can say why its button is grey */
    missing?: ("panel_battery_ops_off" | "battery_write_off" | "panel_account_only" | "pin_not_set")[];
  };
};

export type PanelSolarDevice = {
  node_id: string;
  device: string;
  kind: "inverter" | "battery";
  stale: boolean;
  example: boolean;
  received_at: string;
  /** The name of the declared device, when there is one */
  name?: string;
  /** The fields of the solar_inverter or solar_battery message that a small screen draws; a battery of the list has no stack */
  reading: {
    [key: string]: unknown;
  };
  /** The model and the connection chosen when the device was declared, and the protocol of an inverter family, when it was */
  registration?: {
    model: string;
    connection: "rs232" | "rs485" | "usb" | "can" | "wifi" | "other";
    protocol?: string;
  };
};

export type PanelSolarDeviceAnswer = {
  devices: PanelSolarDevice[];
  totals: PanelSolarTotals;
};

export type PanelSolarHistory = {
  node_id: string;
  device: string;
  kind: "inverter" | "battery";
  minutes: number;
  module?: number;
  every_s?: number;
  retention_days?: number;
  /** When present, every sample is the mean of the numbers recorded in a step of this many seconds (t is the start of the step); a step with nothing recorded is left out */
  step_s?: number;
  samples: {
    t: number;
    [key: string]: unknown;
  }[];
};

export type PanelSolarNotice = {
  id: string;
  /** A stable code the screen translates (solar_battery_low, solar_cells_unbalanced, solar_battery_hot ...) */
  code: string;
  severity: "critical" | "high" | "warning";
  level?: number;
  source: AlarmSource;
  /** The battery module it is about, when it is about one */
  module?: number;
  raised_at: string;
  acknowledged: boolean;
  /** new: not told before or worse; known: the same problem again; silenced: the battery was silenced or its group is in service. In the mode classic every notice is new */
  quiet: "new" | "known" | "silenced";
};

export type PanelSolarNotices = {
  notices: PanelSolarNotice[];
  /** How many battery alarms have a cause that has not ended (the ones listed and the omitted) */
  count: number;
  /** Open notices beyond the first 32 */
  omitted: number;
};

export type PanelSolarTotals = {
  inverters: number;
  batteries: number;
  stale: number;
  pv_w: number;
  load_w: number;
  battery_w: number | null;
  soc_percent: number | null;
  capacity_ah: number | null;
  full_capacity_ah: number | null;
  energy_kwh: number | null;
  grid_present: boolean;
  mode: "power_on" | "standby" | "line" | "battery" | "fault" | "power_saving" | "shutdown" | "unknown" | null | null;
};

export type PanelSummary = {
  mode: "armed" | "disarmed";
  /** Present only while a countdown runs: the time left to leave the house after arming (exit) or to disarm after a door opened (entry); the panel shows it big and sounds it */
  delay?: {
    phase: "exit" | "entry";
    remaining_s: number;
  };
  revision: number;
  time_ms: number;
  nodes: {
    online: number;
    total: number;
  };
  /** The solar part of the summary, in the words of a small panel */
  energy: {
    /** Whether any inverter or battery has reported */
    reporting: boolean;
    pv_w: number;
    load_w: number;
    battery_w: number | null;
    soc_percent: number | null;
    mode: string | null;
    inverters: number;
    batteries: number;
    stale: number;
  };
  alarms: {
    active: number;
    unacknowledged: number;
    items: {
      id: string;
      code: string;
      severity: string;
      source_type: string;
      source_id: string;
      raised_at: string;
      acknowledged: boolean;
    }[];
  };
};

/** What the alarm panels did about the arming mode in force, while alarm.mode_panel_sync is on. The mode of the server applies at once whatever the panels do; only an answer of a node that says accepted is a confirmation. Left out while the setting is off and after a disarm (a panel is not disarmed from the server). A status failed also raises one alarm in the alarm centre, code mode_panel_sync_failed (source type alarm, id mode_panel, severity high), which ends when a try is confirmed, a new try starts, the system is disarmed or the setting is turned off. */
export type PanelSync = {
  mode: "away" | "home" | "night";
  /** The arming profile the mode asks the panels for: away -> away, home -> stay, night -> night */
  profile: string;
  /** none: no alarm panel is known. pending: asked, at least one answer is missing. confirmed: every panel answered accepted. failed: a panel refused, was silent or could not be asked; the reason is in nodes */
  status: "none" | "pending" | "confirmed" | "failed";
  /** Who chose the mode (a user name, or schedule) */
  by: string;
  started_at: string;
  /** Left out while the status is pending */
  settled_at?: string;
  nodes: {
    node_id: string;
    /** refused: the node answered no (reason is its refusal). timeout: no answer in time. unavailable: the command was not sent (reason is the code: commands_disabled, node_unavailable, node_commands_off, profiles_unsupported, unknown_profile, busy, mqtt_unavailable) */
    status: "pending" | "confirmed" | "refused" | "timeout" | "unavailable";
    command_id?: string;
    reason?: string;
  }[];
};

export type PanelVoiceReply = {
  heard: string;
};

/** The refusals that are about the PIN of the person at a panel (a subset of ApiErrorCode). 403 for a wrong PIN or a user with no PIN, 429 while the PIN is locked after too many tries. */
export type PinErrorCode = "wrong_pin" | "pin_locked" | "pin_not_set";

/** The body of a refusal that is about the PIN. The panel reads the `code` (a PinErrorCode), never the words of `error`. */
export type PinRefusal = {
  error: string;
  code: PinErrorCode;
  /** Seconds until the PIN may be tried again (with pin_locked) */
  retry_after_s?: number;
};

/** Text for a person to read, as the log of a node is */
export type PlainText = string;

export type PortSettingsLimits = {
  low_alarm_mv: number;
  low_warn_mv: number;
  high_warn_mv: number;
  high_alarm_mv: number;
};

export type PortSettingsList = {
  enabled: boolean;
  orders: PortSettingsOrder[];
};

export type PortSettingsOrder = {
  id: string;
  node: string;
  device: string;
  chemistry: "lfp" | "lto" | "li-ion";
  nominal_v: number;
  cell_limits?: PortSettingsLimits;
  state: "waiting" | "accepted" | "refused" | "no_answer";
  refusal?: string;
  restart_needed?: boolean;
  at_ms: number;
  by: string;
};

export type PortSettingsRequest = {
  node: string;
  device: string;
  chemistry: "lfp" | "lto" | "li-ion";
  nominal_v: 0 | 12 | 24 | 48;
  cell_limits?: PortSettingsLimits;
};

export type PostAdminConsoleRunRequest = {
  command: string;
  cwd?: string;
  timeout_s?: number;
};

export type PostAdminConsoleUnlockRequest = {
  password: string;
  /** A code of the authenticator app or a recovery code: asked from outside the house while remote.console_second_factor is on */
  code?: string;
};

export type PostAdminFirewallFieldHttpRequest = {
  state: "on" | "off";
  /** Must be true */
  confirm: boolean;
  /** The word field-http typed again */
  confirm_text: string;
};

export type PostAdminFirmwareJobsRequest = {
  kind: "radar" | "solar" | "electrical" | "alarm" | "hmi";
  source: "github" | "upload" | "store";
  upload_id?: string;
  /** With source store: the id of a version held in the store of firmware packages (type:board:version), an older one too to go back; an older one than the node runs also needs allow_downgrade */
  store_id?: string;
  allow_downgrade?: boolean;
  targets: {
    address: string;
    node_id?: string;
  }[];
  panel_user: string;
  panel_password: string;
};

export type PostAdminFirmwareProbeRequest = {
  addresses: string[];
};

export type PostAdminInstallationRequest = {
  bundle: {
    [key: string]: unknown;
  };
  /** true: answer what the import would do and change nothing */
  dry_run?: boolean;
  parts?: ("cameras" | "site" | "electrical" | "network" | "alarm_design" | "solar_design" | "rules" | "automations" | "devices" | "solar_devices" | "energy_alarms" | "users")[];
};

export type PostAdminLanCaRequest = {
  action: "setup" | "renew" | "rotate";
  /** A private IPv4 address of the machine */
  ip: string;
  names?: string[];
  /** Must be true */
  confirm: boolean;
  /** The word lan-ca typed again */
  confirm_text: string;
};

export type PostAdminMachineUpdateApplyRequest = {
  project: string;
  plan_id: string;
  /** The project name typed again, equal to project */
  confirm: string;
  /** The six-digit code of the administrator, passed to the helper and never kept */
  totp?: string;
};

export type PostAdminMachineUpdatePreviewRequest = {
  /** The repository name of a program of the machine, for example ARMOR-SERVER */
  project: string;
};

export type PostAdminMqttAccountsRequest = {
  role: "node" | "hmi-node" | "solar-node" | "electrical-node" | "network-node" | "alarm-node" | "consumer" | "device" | "bridge";
  name: string;
};

export type PostAdminMqttRelaysKindRequest = {
  /** The solar node (battery-write only) */
  node?: string;
  state: "on" | "off";
  /** Must be true: the first confirmation */
  confirm: boolean;
  /** The second confirmation: the node id for battery-write, alarm-state-relay for the other, typed again */
  confirm_text: string;
};

export type PostAdminNodePanelsIdFingerprintRequest = {
  trust?: boolean;
};

export type PostAdminNodesProvisionRequest = {
  node_id: string;
  address: string;
  panel_user?: string;
  panel_password?: string;
  broker_host: string;
  broker_port?: number;
};

export type PostAdminNodesSettingsRequest = {
  node_id: string;
  address: string;
  panel_user: string;
  panel_password: string;
  /** Wrong passwords per minute the node lets through before it locks sign-in (0 for no limit); left out, the node is only read */
  login_limit_per_minute?: number;
};

export type PostAdminNotificationsTestRequest = {
  channel?: "webhook" | "mqtt" | "telegram" | "homeassistant" | "ntfy";
};

export type PostAdminRemoteDdnsSetupRequest = {
  provider: "duckdns" | "cloudflare" | "url";
  domain?: string;
  token?: string;
  zone?: string;
  record_name?: string;
  url?: string;
};

export type PostAdminRemoteWireguardPeersRequest = {
  name: string;
  full_tunnel?: boolean;
};

export type PostAdminRemoteWireguardSetupRequest = {
  endpoint: string;
  port?: number;
  lan?: string;
  subnet?: string;
  route_lan?: string;
};

export type PostAdminSystemUpgradeRequest = {
  mode?: "upgrade" | "full" | "repair";
};

export type PostAdminUpdateBundleInstallRequest = {
  plan_id: string;
  confirm: boolean;
  /** The password of the administrator again, needed when a program goes back to an older version */
  password?: string;
};

export type PostAdminUpdatesRequest = {
  components?: string[];
  force?: boolean;
};

export type PostAiActivityEventsRequest = {
  schema: "armor.vision.activity/v1";
  type: "zone_enter" | "zone_exit" | "dwell" | "loiter" | "line_cross";
  camera_id: string;
  track_id: number;
  label: string;
  timestamp: number;
  timestamp_ms: number;
  authorizes_action: false;
  zone_id?: string;
  zone_name?: string;
  seconds?: number;
  line_id?: string;
  direction?: "to_left" | "to_right";
  /** false: the profile of the arming mode does not tell the people the alarms go to; the event is still recorded */
  notify?: boolean;
  /** A stable identifier of the event, the same on every retry of the same event: the server records it once per camera and answers { raised: false, reason: duplicate } to a repeat */
  event_id?: string;
};

export type PostAiIgnoreProposalsRequest = {
  camera_id: string;
  zones: IgnoreZone[];
};

export type PostAiObservationsRequest = {
  camera_id: string;
  severity: "review" | "high";
  reasons: string[];
  profile: "daylight" | "low-light";
  motion: number;
  motion_ratio?: number;
  /** Rectangles where it moved, in fractions of the picture, the largest first */
  regions?: {
    x: number;
    y: number;
    w: number;
    h: number;
  }[];
  radar_tracks: number;
};

export type PostAiVisionEventsRequest = {
  schema: "armor.vision.event/v1" | "armor.vision.event/v2";
  type: "alert" | "detection";
  camera_id: string;
  zone_id: string;
  zone_name: string;
  track_id: number;
  label: string;
  confidence: number;
  box: number[];
  timestamp: number;
  timestamp_ms: number;
  authorizes_action: false;
  radar_tracks?: number;
  /** Where the followed objects were heading: a unit direction in the picture and a speed in pictures per second */
  vectors?: {
    track_id: number;
    dx: number;
    dy: number;
    speed: number;
  }[];
};

export type PostAlarmCommandRequest = {
  pin?: string;
  node: string;
  action: "arm" | "disarm" | "silence";
  mode?: "away" | "stay";
  force?: boolean;
  /** The id of an arming profile (GET /api/v1/alarm/profiles); only on an arm. Its base is the mode, which may then be left out. The server puts the whole profile inside the command to the node, and only a node whose state says arm_profiles: true is sent one. */
  profile?: string;
};

export type PostAlarmsAcknowledgeRequest = {
  /** Only for the account of a wall panel: its PIN, checked under the lockout of the disarm PIN. Without it the acknowledgement stays unverified and a critical alarm keeps being escalated */
  pin?: string;
};

export type PostCamerasIdStreamTicketRequest = {
  /** auto gives the lighter picture to a person who came from outside the house and the normal one otherwise */
  quality?: "auto" | "normal" | "low";
};

export type PostDevicesIdCommandRequest = {
  command: "on" | "off" | "toggle";
};

export type PostDevicesIdStateRequest = {
  state: DeviceState;
};

export type PostDevicesStateRequest = {
  device_id: string;
  state: DeviceState;
};

export type PostDevicesTrustChallengeRequest = {
  id: string;
};

export type PostDevicesTrustRequest = {
  name: string;
  /** ECDSA P-256 public key, DER SubjectPublicKeyInfo, base64 */
  public_key: string;
};

export type PostDevicesTrustSessionRequest = {
  id: string;
  challenge: string;
  /** ECDSA with SHA-256, DER, base64 */
  signature: string;
};

export type PostElectricalSwitchRequest = {
  node: string;
  switch: string;
  action: "arm" | "close_a" | "close_b" | "open" | "acknowledge";
};

export type PostEnrolmentCodeRequest = {
  /** The https address the phones use to reach this server, e.g. https://armor.local:18080 */
  origin?: string;
};

export type PostModeRequest = {
  /** armed is away. home and night exist only while alarm.arming_modes is on (else 400 modes_disabled) */
  mode: "armed" | "disarmed" | "away" | "home" | "night";
  pin?: string;
  /** Arm a mode that defends nothing (no zones or sensors assigned) anyway; without it the change is refused with 409 no_zones_assigned */
  confirm_unassigned?: boolean;
};

export type PostNetworkCommandRequest = {
  type: "scan_now" | "ping" | "traceroute" | "wake" | "ports" | "http" | "inspect";
  /** The network node; the first one when left out */
  node_id?: string;
  device_id?: string;
  port?: number;
  /** inspect: use the login kept for that device */
  login?: boolean;
};

export type PostPushRegisterRequest = {
  token: string;
  /** The language of the phone's app; the notice of an alarm is told in it */
  language?: "en" | "es" | "de" | "fr" | "it" | "ja" | "zh" | "pt";
};

export type PostPushUnregisterRequest = {
  token?: string;
};

export type PostSolarDevicesRequest = {
  kind: "inverter" | "battery";
  name: string;
  node_id: string;
  /** Taken from the name when omitted */
  device?: string;
  model?: string;
  connection?: "rs232" | "rs485" | "usb" | "can" | "wifi" | "other";
  notes?: string;
};

export type PostSolarRequest = Contracts.SolarInverter | Contracts.SolarBattery;

export type PostStudioElevateRequest = {
  password?: string;
  code?: string;
};

export type PostStudioSessionTotpRequest = {
  challenge: string;
  code: string;
};

export type PostStudioTotpEnableRequest = {
  code: string;
};

export type PostStudioTotpSetupRequest = {
  password: string;
};

export type PostVoiceCommandRequest = {
  text: string;
  language?: "en" | "es" | "de" | "fr" | "it" | "ja" | "zh" | "pt";
  confirmation?: string;
  /** The PIN that silencing by voice asks for in the pin mode; it is not the PIN of the signed-in user */
  silence_pin?: string;
};

export type PostVoicePanicCheckRequest = {
  text: string;
  language?: "en" | "es" | "de" | "fr" | "it" | "ja" | "zh" | "pt";
};

export type Preferences = {
  language?: string;
  theme?: string;
  /** The place the weather is shown for; null when none is chosen */
  weatherPlace?: {
    name: string;
    region: string;
    country: string;
    lat: number;
    lon: number;
  } | null;
};

export type Preflight = {
  ready: boolean;
  checked_at: string;
  blocking: number;
  warnings: number;
  issues: {
    kind: "node" | "panel" | "zone" | "camera" | "device" | "alarm";
    level: "block" | "warn";
    code: "node_offline" | "panel_silent" | "zone_open" | "camera_down" | "opening_open" | "device_offline" | "alarm_unseen";
    id: string;
    /** What the issue is about, such as the zone that is open */
    detail?: string;
  }[];
};

export type PresenceMine = {
  state: ("home" | "away") | null;
  since: string | null;
};

export type PresenceSummary = {
  /** everyone_away when at least one person told the server a word of the last day and all of those words are away; someone_home when one of them is home; unknown when nobody did */
  state: "everyone_away" | "someone_home" | "unknown";
  people: {
    user: string;
    state: "home" | "away";
    since: string;
  }[];
};

export type PreviewTicket = {
  path: string;
  expiresAt: string;
};

/** The Prometheus text exposition format (lines of */
export type PrometheusText = string;

export type PtzCommand = {
  command: "left" | "right" | "up" | "down" | "zoomIn" | "zoomOut" | "stop";
};

export type PtzResult = {
  camera: Camera;
  command: string;
};

export type PublicUser = {
  id: string;
  username: string;
  role: "admin" | "operator" | "viewer" | "panel";
  createdAt: string;
  updatedAt: string;
  hasPin: boolean;
  hasDuress: boolean;
  /** a silent panic phrase is set (the phrase is never shown) */
  hasPanicPhrase?: boolean;
  /** an administrator has allowed this user to have a silent panic phrase (false until one does; a user who had a phrase before this existed keeps being allowed) */
  panicPhraseAllowed?: boolean;
};

export type PushRegistered = {
  registered: boolean;
  devices: number;
};

export type PushStatus = {
  enabled: boolean;
  devices: number;
};

export type PutAccountPanicPhraseRequest = {
  currentPassword: string;
  phrase?: string;
  clear?: boolean;
};

export type PutAccountPinRequest = {
  currentPassword: string;
  pin?: string;
  duress_pin?: string;
  clear?: boolean;
};

export type PutAdminFilesIdRequest = {
  content: string;
  restart?: boolean;
  expect_mtime?: number;
};

export type PutAdminNodePanelsIdRequest = {
  address: string;
  scheme: "http" | "https";
  port?: number;
  fingerprint?: string;
  label?: string;
};

export type PutAlarmDesignRequest = {
  revision: number;
  alarm_design: {
    [key: string]: unknown;
  };
};

export type PutAlarmModesRequest = {
  revision?: number;
  modes: Contracts.ArmingModesModes;
  schedule?: Contracts.ArmingModesSchedule[];
  panel_map?: unknown;
};

export type PutAlarmProfilesRequest = {
  revision?: number;
  profiles: Contracts.ArmProfile[];
};

export type PutElectricalDesignRequest = {
  revision: number;
  electrical: {
    [key: string]: unknown;
  };
};

export type PutMediaCameraIdKindFileProtectedRequest = {
  protected: boolean;
};

export type PutNetworkDesignRequest = {
  revision: number;
  network: {
    [key: string]: unknown;
  };
};

export type PutNetworkDevicesIdLoginRequest = {
  user: string;
  password: string;
};

export type PutNetworkDevicesIdRequest = {
  name?: string;
  notes?: string;
  trusted?: boolean;
  kind?: string;
  /** No notice for the ports this device opens (an administrator; only a device marked as known, and unmarking it ends the mute) */
  mute_ports?: boolean;
};

export type PutNoticesMeRequest = {
  min_level: number | null;
};

export type PutNoticesRequest = {
  min_level?: number;
  group_window_s?: number;
  group_max_level?: number;
  levels?: {
    [key: string]: number;
  };
};

export type PutPreferencesRequest = {
  language?: string;
  theme?: string;
  weatherPlace?: {
    [key: string]: unknown;
  } | null;
};

export type PutPresenceRequest = {
  state: "home" | "away";
};

export type PutSiteRequest = {
  revision: number;
  site: {
    [key: string]: unknown;
  };
};

/** The levels to change, by name (those of EnergyAlarmSettings); one left out goes back to its default */
export type PutSolarAlarmsRequest = {
  [key: string]: number;
};

export type PutSolarDesignRequest = {
  revision: number;
  solar_design: {
    [key: string]: unknown;
  };
};

export type PutSystemConnectionRequest = {
  host?: string;
  port?: number;
  studio_port?: number;
};

export type PutUsersIdPinRequest = {
  pin: string;
  duress_pin?: string;
};

export type RadarEventList = {
  events: (Contracts.RadarEvent & {
    received_at: string;
  })[];
  nodes: string[];
};

export type RecordingStarted = {
  cameraId: string;
  recording: true;
  startedAt: string;
};

export type RemoteCheck = {
  ip: string;
  /** Where this request comes from */
  origin: "local" | "remote";
  /** Where the session was opened; null without a session */
  session_origin: "local" | "remote" | null | null;
  protocol: string;
  forwarded_for: string | null;
  cookie_secure: boolean;
  trust_proxy: boolean | number | string;
  totp_policy: "off" | "remote" | "always";
  totp_enabled: boolean;
  remote_session_ttl_s: number;
  remote_idle_s: number;
  elevation_s: number;
};

export type RemoteState = {
  wireguard: {
    tool: boolean;
    script: boolean;
    configured: boolean;
    running: boolean;
    qr: boolean;
    peers: {
      [key: string]: unknown;
    }[];
    endpoint?: string;
    subnet?: string;
    port?: number;
    lan?: string;
    route_lan?: boolean;
  };
  ddns: {
    script: boolean;
    configured: boolean;
    provider?: string;
    name?: string;
    last_address?: string;
  };
};

export type RemoteTls = {
  /** Whether the root certificate of the installation's authority was found */
  present: boolean;
  /** SHA-256 of the public key of the authority (its SubjectPublicKeyInfo), in base64 */
  pin?: string;
  /** What to paste in the app or to put in a QR code: armor-pin:<host>:<pin>, or armor-pin:<pin> without a host */
  text?: string;
  subject?: string;
  /** When the authority ends */
  not_after?: string;
  /** Why the certificate could not be read (openssl_failed, unreadable_certificate) */
  error?: string;
};

export type RtspDiscovery = {
  paths: string[];
  camera: Camera;
};

export type Rules = {
  schema?: 1;
  /** Time a two-target condition must persist before it is high */
  dwell_ms: number;
  zones: {
    id: string;
    name: string;
    action: "ignore";
    node_id?: string;
    sensor_id?: number;
    x_min_mm: number;
    x_max_mm: number;
    y_min_mm: number;
    y_max_mm: number;
  }[];
};

export type ScreenPushJob = {
  id: string;
  panel_id: string;
  store_id: string;
  /** The version being sent */
  version: string;
  state: "checking" | "signing_in" | "uploading" | "restarting" | "done" | "failed";
  /** Milliseconds since 1970 */
  started: number;
  finished?: number;
  version_before?: string;
  version_after?: string;
  error?: string;
  /** The screen came back with the version it had; it went back to its previous slot by itself */
  rolled_back?: boolean;
  /** Bytes handed to the screen so far */
  sent?: number;
  /** Bytes of the image */
  total: number;
  progress: number;
};

export type ScreenPushRequest = {
  /** The id of a registered node panel over https whose certificate an administrator trusted (the screen) */
  panel_id: string;
  /** The id of a package of the store of type solar-hmi (type:board:version) */
  store_id: string;
  /** The account of the screen's own web access */
  panel_user: string;
  /** Its password: printable ASCII, sent once to the screen and never kept */
  panel_password: string;
};

export type ScreenPushScreen = {
  id: string;
  address: string;
  label?: string;
};

export type ScreenPushStarted = {
  id: string;
};

export type ScreenPushState = {
  enabled: boolean;
  store_enabled?: boolean;
  busy?: boolean;
  screens?: ScreenPushScreen[];
  latest?: ScreenPushJob;
};

/** The security options an administrator sets in Studio. The default of each is the way the server always behaved. nodes.nvs_encryption secrets = the alarm nodes keep the secrets they store (passwords, token, keys) encrypted in their flash (told in the policy message; off by default; no eFuse is burned). alarm.disarm_pin never = no PIN is asked to disarm or silence a siren (the duress PIN is untouched), if_set = asked of a user who has one, always = asked of everybody and a user without one cannot disarm (ARMOR_DISARM_PIN=required fixes it to always and wins over the setting). voice.silence_confirmation is sent to the voice service with every turn (header X-Armor-Policy). alarm.config_hash, server.zone_feed, server.zone_feed_signature and alarm.disarm_pin (left out of the message while it is if_set) reach the panels as the policy message (armor/alarm/{node_id}/policy). server.alarm_state_signature on makes the server publish a signed copy of every alarm state it hears (seq and sig of alarm.schema.json) for readers that must know who sent a state, such as the safety zones of a HYDRA-UMC cell; the key is a file of the server, never shown or stored here. media.rtsp_proxy off puts the camera login in the command line of FFmpeg, visible to every user of the machine. voice.multipart_turn on lets the wall panel send a spoken turn as multipart/form-data with the audio as raw bytes (off: only the older raw request is taken and a multipart one is answered 415). network.login_secure_only on keeps the login stored for a device of the network from a node whose request did not come over TLS or from the machine of the server (off by default: any request of the node). panel.live_events on lets the wall panel listen to the WebSocket /api/v1/panel/events instead of asking the summary every few seconds (off: the panels on it are closed with 4403 and ask as before). client.device_lock is what the phone app asks of its user with the lock of the phone (fingerprint, face or the phone PIN): user = the switches of the app decide, sensitive = also before arming, disarming and unlocking, always = also to open the app; it can only raise what the person chose, and a phone without any lock is never shut out. client.trusted_devices on lets a phone register a key pair that stays in it (POST /api/v1/devices/trust) and renew its session by signing a challenge, for client.trusted_session_h hours (1 to 720, default 72), instead of typing the password and the code again; off (the default) answers 404 on those routes. voice.turn_max_bytes and voice.reply_audio_max_bytes are the most audio of a spoken turn and the most spoken answer handed back in the binary form, in bytes (the environment of the server is where they start) */
export type SecuritySettings = {
  "alarm.disarm_pin"?: "never" | "if_set" | "always";
  /** What the voice assistant asks before silencing the alarms. challenge = a number of two digits that is not said aloud and is shown on the screen of the panel; only a panel that shows it can silence by voice (any other client fails closed) */
  "voice.silence_confirmation"?: "off" | "pin" | "double_turn" | "challenge";
  /** The arming modes home and night besides away (off: the system only arms and disarms) */
  "alarm.arming_modes"?: boolean;
  /** Going to a mode that defends LESS than the current one asks for the PIN of a disarm (required) or not */
  "alarm.mode_downgrade_pin"?: "required" | "not_required";
  /** The timetable of the arming modes changes the mode by itself (it needs alarm.arming_modes) */
  "alarm.mode_schedule"?: boolean;
  /** The timetable may go to a mode that defends less than the current one (off: it only keeps or raises the defence, and never disarms) */
  "alarm.mode_schedule_lowers"?: boolean;
  /** Choosing away, home or night also arms the alarm panels with the profile that goes with it: away arms the profile away, home arms stay and night arms night (off: the modes decide only what the server defends; it needs alarm.arming_modes and, to reach a panel, ARMOR_ALARM_COMMANDS=1) */
  "alarm.mode_panel_sync"?: boolean;
  "alarm.config_hash"?: boolean;
  /** A warning in the alarm centre (code alarm_siren_fault) while an alarm panel reports that the wiring of its siren is open, shorted or unreadable (off: the report is kept but nothing is raised) */
  "alarm.siren_fault_notice"?: boolean;
  "server.zone_feed"?: boolean;
  "server.zone_feed_signature"?: boolean;
  /** The server also publishes each alarm state it hears, signed with the key of the installation, on armor/alarm/{node_id}/state (off: it publishes nothing there; on: every one it publishes is signed) */
  "server.alarm_state_signature"?: boolean;
  /** With the signed copy on, only a state that reached the server over MQTT or over HTTP with the token of its own node is signed; a state said over HTTP with the shared ingest token is kept and acted on but not signed. Off, the default: every state is signed. */
  "server.alarm_state_signature_node_only"?: boolean;
  /** The proxy of the node panels may open a panel registered over plain http. Off, the default: only an https panel whose certificate fingerprint is trusted is opened, and a panel over plain http answers 403 panel_http_disabled. Turning it on lowers security and asks for a new proof of identity. */
  "panel.proxy_http"?: boolean;
  /** From outside the house, unlocking the root console asks for a code of the second factor besides the password, and an account without a second factor cannot unlock it from there. Off: the password alone, as before. */
  "remote.console_second_factor"?: boolean;
  /** From outside the house, with the remote policy operate or view, every route that asks for an administrator is closed by the route itself and not by a list of paths: under operate only the few routes that operate the house stay open, and a secret is not read. Off: only the older list of paths closes administering from outside. */
  "remote.gate_by_route"?: boolean;
  /** A firmware job from GitHub refuses to put on a node a version older than the one it runs, unless the job says it may (allow_downgrade, written in the audit trail). */
  "admin.firmware_refuse_downgrade"?: boolean;
  /** On: the server may open connections for a camera at any address (the audit trail notes a camera saved at an address outside the house). Off, the default: only an address of the house (10/8, 172.16/12, 192.168/16, a unique local IPv6 address) is accepted for a camera and connected to, the host name checked on the address it resolves to. Turning it on lowers security and asks for a new proof of identity. */
  "cameras.allow_public_hosts"?: boolean;
  /** A disarm with the duress PIN leaves exactly the trace of a normal disarm in the history and the audit trail, and the session that disarmed sees a normal disarmed state and no alarm; the silent alarm still reaches the wall panels, the other sessions and the places the alarms go to, and what tells the two apart is kept in a record only an administrator with a recent proof of identity reads (GET /api/v1/alarm/duress-log). Off, the default: the duress disarm is recorded as it always was. Turning it off again lowers security and asks for a new proof of identity. */
  "alarm.duress_hide_trail"?: boolean;
  "media.rtsp_proxy"?: boolean;
  "network.login_secure_only"?: boolean;
  /** A Studio session in use gets a new id and cookie each time it is renewed, and the previous id keeps working for 30 seconds so requests already in flight are not signed out. Off, the default, the id lasts as long as the session. Turning it off again lowers security and asks for a new proof of identity. */
  "session.rotate_id"?: boolean;
  /** Requests from outside the house and the VPN are taken at all. Off, the default, every one is answered 403 public_access_off. On, a request from outside still needs TLS, a control token of 32 characters or more and a sign-in password of 12 or more (403 public_access_unsafe with the reasons, or 403 tls_required), and an address that fails to sign in too often is closed with 429 public_login_locked. Turning it on lowers security and asks for a new proof of identity. */
  "network.public_access"?: boolean;
  /** A signed-in person may let their phone tell the server only the word home or away (PUT /api/v1/presence/me), and the automations may have a presence trigger. The position of the phone never reaches the server. Off: the routes answer 404 and the trigger never fires. */
  "presence.by_user"?: boolean;
  /** An administrator may ask for a code of one use and five minutes (POST /api/v1/admin/enrolment-code) for the QR that sets up an app on a phone, and a phone reads the public facts of the server with it (GET /api/v1/enrolment/{code}). The code carries no secret. Off: both routes answer 404. */
  "client.enrolment_code"?: boolean;
  /** An administrator may download the public certificate of the local CA of the LAN (GET /api/v1/security/lan-ca); the private key is never served. Turning it on lowers the security. */
  "network.lan_ca"?: boolean;
  /** How many days snapshots are kept; 0 = the general limit applies. */
  "media.retention_snapshot_days"?: number;
  /** How many days recordings are kept; 0 = the general limit applies. */
  "media.retention_recording_days"?: number;
  /** Search by meaning in ARMOR-VISION (reads personal data). It cannot be on while vision.semantic_search_ack is off. */
  "vision.semantic_search"?: boolean;
  /** Licence plate reading in ARMOR-VISION (reads personal data). It cannot be on while vision.plates_ack is off. */
  "vision.plates"?: boolean;
  /** Face recognition in ARMOR-VISION (biometric data, only people who enrolled). It cannot be on while vision.faces_ack is off. */
  "vision.faces"?: boolean;
  /** The privacy notice of search by meaning was read. */
  "vision.semantic_search_ack"?: boolean;
  /** The privacy notice of plate reading was read. */
  "vision.plates_ack"?: boolean;
  /** The privacy notice of face recognition was read. */
  "vision.faces_ack"?: boolean;
  /** The server keeps the events of the vision service (an alert zone or a detection zone) in a timeline with the evidence taken when it was seen, for the review panel of Studio (GET /api/v1/vision/timeline). Off, the default, nothing is kept. */
  "vision.timeline"?: boolean;
  /** The observation service judges where each radar track falls in a camera's picture, from the places the site design gives the radars and cameras (off: a radar track anywhere in the area a camera covers counts for that camera). It is told in the context (options.spatial). */
  "ai.spatial"?: boolean;
  /** The observation service may study the pictures of the cameras while the system is disarmed and propose parts of the picture to ignore (a tree, a road). Nothing is applied until an administrator accepts a proposal. It is told in the context (options.learn). */
  "ai.learn"?: boolean;
  /** How many days an entry of the timeline is kept before it is pruned. */
  "vision.timeline_days"?: number;
  /** GET /metrics answers the numbers of the server in the Prometheus text form to the bearer token ARMOR_METRICS_TOKEN (off: 404) */
  "metrics.prometheus"?: boolean;
  /** The server asks the address ARMOR_HEARTBEAT_URL every ARMOR_HEARTBEAT_INTERVAL_S seconds, so a service outside the house can tell the owner when the pings stop */
  "heartbeat.enabled"?: boolean;
  /** The server writes a copy of what the nodes send (and why a message was refused) to a JSON-lines file in its data directory that ARMOR-SIMULATOR plays with --replay; fields named like a secret are left out and the file is limited and rotated (off, the default: nothing is written) */
  "ingest.recording"?: boolean;
  "login.country_alert"?: boolean;
  /** A channel of an electrical node whose own reading is old is left out of the grid figure and the graphs and marked as having no data */
  "electrical.set_aside_old_readings"?: boolean;
  "voice.multipart_turn"?: boolean;
  /** A phone of a signed-in operator or administrator may speak to the voice gateway through POST /api/v1/voice/mobile-turn. Turning it on lowers the security. */
  "voice.mobile_turn"?: boolean;
  /** The wall panel may send short chunks of audio to the voice gateway to hear its wake word (on this machine; off - the route answers 403 and nothing is passed on) */
  "voice.wake_word"?: boolean;
  "voice.panic_phrase"?: boolean;
  /** Disarming by voice asks for a PIN. Off: a spoken disarm with its spoken yes is enough (wall panel, phone, Studio). On: the panel says to use the screen and a written or spoken command needs the PIN of the signed-in user. alarm.disarm_pin always keeps asking whatever this says */
  "voice.disarm_pin_required"?: boolean;
  /** The hidden gesture of the apps (POST /api/v1/alarm/panic-gesture) raises the silent duress alarm. Off: the route answers 404 and the apps do not offer the gesture. */
  "client.panic_gesture"?: boolean;
  "voice.panic_cooldown_s"?: number;
  /** Studio may ask the admin agent to open or close the two switches of the broker rules that no install turns on (off - the routes answer 403 - each change also needs two confirmations and the one-time code of the authenticator) */
  "admin.acl_relays"?: boolean;
  /** Studio may ask the admin agent to let the field network also reach the server's port over HTTP (off - the routes answer 403 - each change also needs a confirmation and the one-time code of the authenticator) */
  "admin.field_http"?: boolean;
  /** The server refuses the text of an environment file from a maintenance agent that does not hide the secrets itself (off - an older agent is accepted and the server hides them; on - the answer is 409 agent_not_masking and no secret is relayed) */
  "admin.require_masked_agent"?: boolean;
  "panel.live_events"?: boolean;
  /** The panels of the nodes are served from a second origin (another port, or another name) and not from the origin of the API, entered with a ticket of one use (POST /api/v1/admin/node-panels/{id}/ticket), so that a script of a node runs without the session of the administrator who opens it. On is the default; off, the panels are served from the origin of the API as they were before. While it is on, /api/v1/nodes/{id}/panel/ answers 403 panel_origin_required and the API refuses any request whose Origin is the second origin (403 panel_origin_forbidden). */
  "panel.separate_origin"?: boolean;
  /** The account of a wall panel may read the check before arming (GET /api/v1/preflight) to show what is wrong when the person presses Arm. Off: it answers 403 and the panel arms as before. */
  "panel.preflight"?: boolean;
  /** The account of a wall panel may read a still picture of a camera (GET /api/v1/cameras/{id}/snapshot), at most one every two seconds for each camera. Off: it answers 403. */
  "panel.camera_view"?: boolean;
  /** The account of a wall panel may ask the firmware store for a newer version of the solar screen and download it, read only (GET /api/v1/panel/firmware and /image; the store has to be on too). Off: it answers 403. Turning it on lowers security and asks for a new proof of identity. */
  "panel.firmware"?: boolean;
  /** The account of a wall panel may read the solar equipment cut down for a small screen (GET /api/v1/panel/solar and below). Off: it answers 403. */
  "panel.solar"?: boolean;
  /** The account of a wall panel may reset the statistics counters of a battery or clear its errors (fault_clear, after it has read the battery again several times), and nothing else, with its PIN at every step, while solar.battery_write is on too. Firmware and battery settings stay in Studio. Off: it answers 403. */
  "solar.panel_battery_ops"?: boolean;
  /** A device command URL that points at the machine of the server itself (localhost, 127.x) is refused with 400 local_command_url when a device is made or its commands change; URLs already saved are kept. */
  "devices.refuse_local_command_url"?: boolean;
  /** A camera or a device may be made or changed with an address of the server itself (localhost, 127.x, ::1 and their other forms), for simulators and tests on the same machine. Off: a camera is refused with 422 camera_host_loopback and a device command URL with 400 local_command_url; what is already saved is kept. Turning it on is a loss of protection. */
  "devices.allow_loopback"?: boolean;
  /** The solar wall screen may have the voice gateway write down an order said to it (POST /api/v1/panel/solar/voice), while panel.solar is on too; the server carries nothing out. ARMOR_PANEL_VOICE, when set on the server, fixes it. Off: it answers 403. */
  "panel.voice"?: boolean;
  /** The solar wall screen may silence a battery notice, or make it alert again, with the PIN of its account typed each time (POST /api/v1/panel/solar/notices/silence), while panel.solar is on too. ARMOR_PANEL_SILENCE, when set on the server, fixes it. Off: it answers 403. */
  "panel.silence"?: boolean;
  /** The server listens for the Wi-Fi dongle of an inverter and reads it, only the addresses listed in solar-wifi-dongle.json of its data directory. The dongle protocol has no authentication; the server only reads. Off: no port is open. Turning it on lowers security. */
  "solar.wifi_dongle"?: boolean;
  /** When a node or an alarm panel raises a high or critical alarm (or a node alert level goes to high), the cameras that the site design says cover it take the photo and video of the capture settings. Off: only the vision service starts a capture. */
  "capture.on_alarm"?: boolean;
  /** The most captures one minute of alarms may start in all. */
  "capture.on_alarm_per_min"?: number;
  /** Besides the whole state, the console channel /api/v1/events sends {type, id, version} notices when an alarm, a device, a solar device, a network node or a design changes. Off: the state only. */
  "live.events"?: boolean;
  /** The automations with a schedule trigger run, only while the system is armed away (presence simulation). Off: no schedule ever runs. */
  "vacation.mode"?: boolean;
  /** The critical commands (alarm_command, electrical_command) are published with a nonce and an HMAC-SHA256 signature of this installation. Off: unsigned. */
  "commands.require_sig"?: boolean;
  /** The orders to the node itself (node_control_command), the battery orders (solar_battery_command) and the policy of the alarm panels (alarm_policy) are published with a nonce and an HMAC-SHA256 signature made with the key of the node. Off: unsigned. The key is given with the token of the node while this option or commands.require_sig is on. */
  "commands.sign_node_orders"?: boolean;
  /** The shared ingest token is no longer accepted by the routes the nodes speak to: each node has to hold its own token (derived from the shared one). Off, the default, so boards already in the field keep working; ingest_shared_token_nodes lists the nodes that still used the shared token. ARMOR_INGEST_STRICT=1 is where it starts. Turning it off again lowers security and asks for a new proof of identity. */
  "nodes.ingest_strict"?: boolean;
  /** This server may order a gateway node to write to a Pylontech battery (clock, counters, limits, outputs, serial number, firmware). Off, the default: the battery-ops routes answer 403 battery_write_disabled. ARMOR_BATTERY_WRITE=1 is where it starts. Turning it on lowers security and asks for a new proof of identity. */
  "solar.battery_write"?: boolean;
  /** Studio may change the settings a node judges its batteries by (never the battery). Turning it on lowers the security. */
  "solar.port_settings"?: boolean;
  /** The battery service mode, in which a group that does not report is not taken for broken. Turning it on lowers the security. */
  "solar.service"?: boolean;
  /** The server keeps a store of the firmware images the nodes may be offered. Turning it on lowers the security. */
  "admin.firmware_store"?: boolean;
  /** Only an administrator may forget nodes and rewrite the zone rules (off: an operator may too). Turning it off lowers the security. */
  "nodes.admin_only_changes"?: boolean;
  /** An administrator may upload one signed file that updates the programs of this machine without GitHub; it is checked first, nothing is installed until asked, and a service that is not well afterwards takes everything back. Off, the default: the routes answer 403 update_bundle_disabled. ARMOR_UPDATE_BUNDLE=1 is where it starts. Turning it on lowers security and asks for a new proof of identity. */
  "admin.update_bundle"?: boolean;
  /** An administrator may order this server to send a package of the firmware store to the solar screen over HTTPS pinned to the certificate trusted for its panel (POST /api/v1/admin/firmware/screen-push); the screen has to allow it too and the store has to be on. Off, the default: the route answers 403 firmware_screen_push_disabled. ARMOR_FIRMWARE_SCREEN_PUSH=1 is only where it starts. */
  "admin.firmware_screen_push"?: boolean;
  /** BENCH MODE: a firmware file uploaded to the server may go to the nodes without the signature of a release (an image of a release, or an upload with its .sig2 file, is taken whatever this says). Off, the default: an upload without the signature is refused (upload_no_signature). ARMOR_FIRMWARE_UNSIGNED_UPLOADS=1 is where it starts. Turning it on lowers security and asks for a new proof of identity. */
  "admin.firmware_unsigned_bench"?: boolean;
  /** This machine offers the Android apps it holds to the apps on the local network, and an administrator may upload an APK. Off, the default: no app is offered and the upload, download and removal routes answer 403 app_updates_disabled. ARMOR_APP_UPDATES=1 is where it starts. Turning it on lowers security and asks for a new proof of identity. */
  "admin.app_updates"?: boolean;
  /** Studio and the phone may ask the maintenance agent to update the programs of this machine (a preview first, then the project typed again and a signed release). Off, the default: the routes answer 403 machine_update_disabled. ARMOR_CM5_UPDATE=1 is where it starts. Turning it on lowers security and asks for a new proof of identity. */
  "admin.cm5_update"?: boolean;
  /** An administrator may set up encrypted, scheduled backups of the data directory and make or prove one (the /api/v1/admin/backup routes). Off: they answer 403 backup_disabled. */
  "admin.backup"?: boolean;
  /** A firmware job from GitHub follows the staged rollout of the settings (/api/v1/admin/firmware/rollout): the channel stable or beta, a percent of the nodes at a time, and the way back for a node that does not come back. Off: a job updates every node it was given with the latest release, as always. */
  "admin.firmware_rollout"?: boolean;
  /** When the grid draw is over the limit, the devices listed as not critical are switched off one at a time and on again below the restore level. Off: nothing is ever shed. */
  "electrical.load_shedding"?: boolean;
  /** The server works out the energy balance of the house and watches it for information (GET /api/v1/electrical/balance). Off: 404 and nothing is watched. */
  "electrical.balance"?: boolean;
  "client.device_lock"?: "user" | "sensitive" | "always";
  "client.trusted_devices"?: boolean;
  "client.trusted_session_h"?: number;
  "nodes.nvs_encryption"?: "off" | "secrets";
  "voice.turn_max_bytes"?: number;
  "voice.reply_audio_max_bytes"?: number;
  /** The wall panel may ask for an alarm to be said out loud (off: 404) */
  "alarm_audio.spoken"?: boolean;
  /** Administrators may upload a sound for an alarm origin and the wall panel may ask for it (off: nothing is accepted or served) */
  "alarm_audio.custom_sounds"?: boolean;
  /** Administrators and operators may ask for the summary of a day (GET /api/v1/summary/daily; off: 404) */
  "summary.daily"?: boolean;
  /** The server takes the activity events of ARMOR-VISION (POST /api/v1/ai/activity-events); on by default; off: it answers { raised: false, reason: feature_off } and reads nothing, and an alert zone raises no alarm. Turning it off lowers the security. */
  "vision.activity_events"?: boolean;
  /** Administrators and operators may ask for the activity heat map of a camera (GET /api/v1/vision/heatmap; off: 404) */
  "vision.heatmap"?: boolean;
  /** Where the live ARMOR-VISION service listens: an http or https origin such as http://127.0.0.1:8765, with no sign-in, path or query in it. Empty: not set up (the heat map answers 503). The heat map is asked of that service, which keeps the activity engine in memory */
  "vision.service_url"?: string;
  /** Whether the server holds a token for the live vision service (ARMOR_VISION_SERVICE_TOKEN or ARMOR_VISION_SERVICE_TOKEN_FILE). Read only: the token itself is never sent, shown or stored here */
  "vision.service_token_set"?: boolean;
  /** The live service may be on another machine (off: only a loopback address, 127.x, ::1 or localhost, is used and any other answers 503; turning it on is a loss) */
  "vision.service_remote"?: boolean;
  /** The most seconds a node's own announcement or health report of planned maintenance may hold back its offline alerts; a longer one is cut to this, not ignored (ARMOR_NODE_MAINTENANCE_MAX_S is where it starts). Raising it is a loss of security */
  "nodes.maintenance_max_s"?: number;
  /** The days the daily log keeps (the readings of the sensors and the power of the house the summary of a day uses; tuning, not a protection) */
  "summary.log_days"?: number;
  /** The most often a reading of one sensor is logged, in seconds */
  "summary.reading_every_s"?: number;
  /** The most often the power of the house is logged, in seconds */
  "summary.power_every_s"?: number;
  /** An intrusion alarm that a disarm ends within this many seconds counts as a false alarm in the summary of a day (0: none is inferred) */
  "summary.false_alarm_s"?: number;
  /** The most seconds one summary of a day or heat map may run (tuning; it is not a protection) */
  "reports.timeout_s"?: number;
  /** How many reports may wait for their turn before the answer is 503 report_busy */
  "reports.queue_max"?: number;
  /** How many requests a minute the two report routes answer, together */
  "reports.requests_per_minute"?: number;
};

export type SecuritySettingsState = {
  settings: SecuritySettings;
  stored: SecuritySettings;
  defaults: SecuritySettings;
  locked: string[];
  /** The nodes that spoke with the shared ingest token since the server started and have not spoken with their own token since (give them one before turning nodes.ingest_strict on) */
  ingest_shared_token_nodes?: {
    /** The node id the message claimed, or (no node id) when it had none */
    node_id: string;
    last_seen: string;
    messages: number;
  }[];
};

export type ServerInfo = {
  service: "armor-server";
  /** Only for a signed-in client */
  version?: string;
  /** Only for a signed-in client */
  uptime_s?: number;
  /** The version of the contracts (ARMOR-COMMON) this server was checked against; only for a signed-in client */
  contract?: string;
  /** Only for an operator */
  mode?: "armed" | "disarmed";
  /** Only for an operator */
  live_video?: boolean;
  /** Only for an operator */
  mqtt?: boolean;
};

export type ServiceBattery = {
  serial: string;
  brand?: string;
  /** true for a key the owner made up for a battery with no readable serial; the key starts with SYN-, the prefix no real serial may take; left out for a real serial */
  synthetic?: boolean;
};

export type ServiceList = {
  time_ms: number;
  /** False where the machine has none */
  systemd: boolean;
  services: {
    id: string;
    name: string;
    family: string;
    description?: string;
    kind: string;
    state: string;
    sub_state?: string;
    unit?: string;
    enabled?: boolean;
    pid?: number;
    since_ms?: number;
    memory_bytes?: number;
    restarts?: number;
    port?: number;
  }[];
};

export type ServiceOrder = {
  id: string;
  node: string;
  device: string;
  op: "start" | "step" | "answer" | "extend" | "close" | "cancel";
  session_id: string;
  state: "waiting" | "accepted" | "refused" | "no_answer";
  refusal?: string;
  busy_by?: string;
  at_ms: number;
  by: string;
};

export type ServiceRequest = {
  node: string;
  device: string;
  op: "start" | "step" | "answer" | "extend" | "close" | "cancel";
  /** 16 hexadecimal digits; the server makes one for a start that gives none, every later order repeats it */
  session_id?: string;
  /** move_out and move_in are the two linked halves of moving one battery to another group or node */
  case?: "short" | "long" | "swap" | "add" | "move_out" | "move_in";
  /** move_in: the session of the move_out it belongs to (required); move_out: the session of the move_in that is expected (optional); 16 hexadecimal digits; never with another case */
  link_session_id?: string;
  expected_minutes?: number;
  battery?: ServiceBattery;
  position?: number;
  bridge?: boolean;
  origin?: "screen" | "studio" | "phone" | "server";
  to?: "group_off" | "removed" | "rewired" | "group_on" | "verifying";
  answer?: "keep_waiting" | "leave_retired" | "new_battery" | "missing_battery" | "accept_voltage" | "check_cable";
  serial?: string;
  serial_source?: "qr";
  add_minutes?: number;
  reason?: string;
};

export type ServiceSeen = {
  /** The address of the module on the bus */
  n: number;
  serial: string;
  synthetic?: boolean;
};

/** The latest state the node published for a session (the fields of the solar_service_state message of the shared contract) */
export type ServiceSession = {
  node: string;
  device: string;
  session_id: string;
  case: "short" | "long" | "swap" | "add" | "move_out" | "move_in";
  /** The other half of a move of one battery between groups or nodes (move_out and move_in); the server fills the one the node did not know */
  link_session_id?: string;
  /** no_partner: the battery left and no session has taken it in yet; partner_open: the other half is still open; partner_cancelled: the other half was cancelled and the battery is still in transit */
  link_warning?: "no_partner" | "partner_open" | "partner_cancelled";
  phase: "preparing" | "group_off" | "removed" | "rewired" | "group_on" | "verifying" | "awaiting_answer" | "closed" | "cancelled";
  group_data: "reading" | "partial" | "none";
  blind_from?: number;
  elapsed_s: number;
  expected_s?: number;
  overdue: boolean;
  question: "none" | "overdue" | "serial_new" | "serial_missing" | "count_mismatch" | "voltage_mismatch" | "cable_check" | "serial_conflict";
  outcome?: "reinstated" | "retired" | "replaced" | "added" | "moved_out" | "moved_in";
  by?: string;
  at_ms: number;
  /** Where the session was opened */
  origin?: "screen" | "studio" | "phone" | "server";
  /** The serial of the module the session is about (a key that starts with SYN- when the owner made it up) */
  battery?: string;
  /** true when `battery` is a key the owner made up for a battery with no readable serial; left out otherwise */
  synthetic?: boolean;
  /** The lowercase id of the maker of the module, as in its label */
  brand?: string;
  /** Where the history of that module is: /api/v1/solar/batteries?serial= */
  book?: string;
  /** The address of the module on the bus of its port when the session opened (the sticker of the slot says port and address). The group is `device` (the port); addresses shift, the module is known by its serial */
  position?: number;
  master_involved?: boolean;
  bridge?: boolean;
  /** The serials that must answer when the group is back */
  modules_expected?: string[];
  /** The serials the group answers with now and the address each one has now */
  modules_seen?: ServiceSeen[];
  /** How far the module that came back is from the group, in millivolts */
  voltage_delta_mv?: number;
  /** The difference is over service.max_voltage_delta_mv; it only warns */
  voltage_over?: boolean;
  /** Codes of what the assistant tells before the steps; the texts live in each client */
  warnings?: ("current_flowing" | "master_removal" | "chain_cut" | "power_cycle_required" | "bridge_possible" | "voltage_check_needed")[];
  /** Seconds past the time the owner gave; the reminder every hour is for the screens only */
  overdue_s?: number;
  /** The session was opened or ended on the node without this server and was taken when the node spoke again */
  reconciled?: boolean;
  /** The serials seen twice or taken somewhere else: none of them is registered while this is there */
  serial_conflict?: string[];
  reason?: string;
};

/** The saved design of the house; revision 0 and a null document when none has been saved. The document is stored as the editor wrote it and its size is limited, not its shape. */
export type SiteDesign = {
  revision: number;
  updated_at?: string;
  updated_by?: string;
  site?: {
    [key: string]: unknown;
  } | null;
};

export type SolarAlarmSettings = {
  settings: EnergyAlarmSettings;
  defaults: EnergyAlarmSettings;
};

/** The saved design of the solar installation; revision 0 and a null document when none has been saved. */
export type SolarDesign = {
  revision: number;
  updated_at?: string;
  updated_by?: string;
  solar_design?: {
    [key: string]: unknown;
  } | null;
};

export type SolarDeviceRegistration = {
  node_id: string;
  device: string;
  kind: "inverter" | "battery";
  name: string;
  model: string;
  connection: "rs232" | "rs485" | "usb" | "can" | "wifi" | "other";
  notes: string;
  created_at: string;
};

export type SolarDongleStatus = {
  state: "off" | "not_listening" | "listening";
  /** Why it is not listening: no_file, file_not_json, file_refused or cannot_listen; empty otherwise */
  reason: string;
  /** address:port while it listens */
  listen?: string;
  dongles: {
    address: string;
    device: string;
    connected: boolean;
    /** The dongle has answered the first heartbeat */
    ready: boolean;
    heard_s_ago?: number;
  }[];
  refused?: {
    address: string;
    seconds_ago: number;
  };
};

export type SolarEnergy = {
  days: {
    date: string;
    pv_kwh: number;
    load_kwh: number;
    battery_in_kwh: number;
    battery_out_kwh: number;
  }[];
};

export type SolarExamplesRemoved = {
  removed: number;
};

export type SolarFullCharges = {
  batteries: {
    /** node/device */
    id: string;
    charges: {
      ended_ms: number;
      minutes: number;
      mean_gap_mv: number;
      max_gap_mv: number;
    }[];
  }[];
};

export type SolarHistory = {
  node_id: string;
  device: string;
  kind: "inverter" | "battery";
  minutes: number;
  samples: {
    t: number;
    [key: string]: unknown;
  }[];
  /** Only when a module was asked for: the same number */
  module?: number;
  /** With a module: the seconds between two recorded points of the last day (older ones are five-minute averages) */
  every_s?: number;
  /** With a module: the days its history is kept; 0 when the server does not record by module */
  retention_days?: number;
  /** Only when points was asked for and the recorded samples were more: every sample is the mean of a step of this many seconds */
  step_s?: number;
};

export type SolarOverview = {
  devices: {
    node_id: string;
    device: string;
    kind: "inverter" | "battery";
    /** The latest message of the solar contract, an inverter or a battery */
    reading: Contracts.SolarInverter | Contracts.SolarBattery;
    received_at: string;
    stale: boolean;
    example?: boolean;
    /** Battery only - the extremes of the cells today, per module (the lowest and highest cell with its number and the moment, the widest gap of the module) and the widest gap of the whole bank */
    day_cells?: {
      date: string;
      bank_delta_v: number;
      /** The reading that gave the widest gap of the bank - when, and the module and cell at each end */
      bank?: {
        at: number;
        low: {
          module: number;
          cell: number;
          v: number;
        };
        high: {
          module: number;
          cell: number;
          v: number;
        };
      };
      /** When somebody started the day again */
      reset_at?: number;
      /** Readings left out of the extremes, newest first - a voltage no cell can have (range) or a wide gap that the next reading did not repeat (unconfirmed) */
      discarded?: {
        at: number;
        module: number;
        cell?: number;
        v?: number;
        delta_v?: number;
        reason: "range" | "unconfirmed";
      }[];
      modules: {
        n: number;
        delta_v: number;
        min: {
          v: number;
          cell: number;
          /** Milliseconds since 1970 */
          at: number;
        };
        max: {
          v: number;
          cell: number;
          /** Milliseconds since 1970 */
          at: number;
        };
      }[];
    };
    /** Battery only - the newest entries of the modules' own event logs that the node has read, newest first, in the battery's words (the protection names are never decoded) */
    events?: {
      n: number;
      /** Milliseconds since 1970 when the server first saw the entry */
      seen_at: number;
      event: {
        index: number;
        /** The battery's own clock as it prints it */
        time: string;
        voltage_v?: number;
        current_a?: number;
        temperature_c?: number;
        percent?: number;
        base_state?: string;
        voltage_state?: string;
        current_state?: string;
        temperature_state?: string;
        coulomb_state?: string;
        /** As the console prints it, the number and the mnemonic (0x2 PHV) */
        power_events?: string;
        battery_events?: string;
        system_fault?: string;
      };
    }[];
    registered?: SolarDeviceRegistration;
  }[];
  /** Declared devices with no reading yet */
  waiting: SolarDeviceRegistration[];
  /** The newest summary each solar gateway node published to armor/solar/{node_id}/system (its totals and the alerts it raised on its own), with whether it is stale; empty when no node has published one */
  systems?: {
    node_id: string;
    summary: Contracts.SolarSystem;
    received_at: string;
    stale: boolean;
  }[];
  totals: {
    inverters: number;
    batteries: number;
    stale: number;
    pv_w: number;
    load_w: number;
    /** The sum of the grid power the inverters report (positive while taking from the grid); null when none reports it */
    grid_w?: number | null;
    battery_w: number | null;
    soc_percent: number | null;
    capacity_ah: number | null;
    full_capacity_ah: number | null;
    energy_kwh: number | null;
    grid_present: boolean;
    mode: "power_on" | "standby" | "line" | "battery" | "fault" | "power_saving" | "shutdown" | "unknown" | null | null;
  };
  catalog: {
    /** The inverter families that can be declared (the last is other) */
    inverter_models: string[];
    /** The battery models that can be declared (the last is other) */
    battery_models: string[];
    connections: ("rs232" | "rs485" | "usb" | "can" | "wifi" | "other")[];
    /** By model, the figures of the manuals of the models that have them */
    battery_profiles?: {
      [key: string]: {
        [key: string]: unknown;
      };
    };
    /** By model, the name to show (other is worded by each client, in its language) */
    labels?: {
      [key: string]: string;
    };
    /** By inverter family, the dialect of its serial protocol */
    inverter_dialects?: {
      [key: string]: string;
    };
    /** The equipment protocols a gateway node reads (src/armor_common/solar_protocols.json) */
    protocols?: {
      id: string;
      label: string;
      message: "inverter" | "battery";
      port_kind: string;
      dialect: string;
      baud: number;
      framing?: string;
      physical?: string;
      commands?: string[];
      fields?: string[];
      status: "decoded" | "partial";
      note?: string;
    }[];
    ant_bms?: {
      cell_counts: number[];
      currents_a: number[];
    };
  };
};

export type SolarServiceList = {
  enabled: boolean;
  /** service.max_voltage_delta_mv and the reminder of the screens (every reminder_minutes, on the screens only) */
  settings?: {
    max_voltage_delta_mv?: number;
    reminder_minutes?: number;
    reminder_on?: string;
  };
  sessions: ServiceSession[];
  orders: ServiceOrder[];
};

/** The bare status text (Unauthorized, Not Found) that a route answers with when it sends the status alone */
export type StatusText = string;

export type StoredDiagnostic = {
  at: string;
  /** The administrator who asked for it */
  requested_by: string;
  data: Contracts.NodeControlResultDiagnosticsPackage;
};

export type StreamTicket = {
  path: string;
  expiresAt: string;
  /** The picture the ticket gives */
  quality?: "normal" | "low";
};

/** What the signed-in person may do and what this server offers, so Studio and the phone show or hide from one place. The routes still check the role. A client that finds no such field (an older server) allows what the role allows, as before, and hides what needs a feature it was not told about */
export type StudioCapabilities = {
  version: 1;
  actions: {
    arm: boolean;
    disarm: boolean;
    acknowledge: boolean;
    /** Change devices, cameras, rules and the installation */
    operate: boolean;
    /** Move, record and take photos with the cameras */
    camera_control: boolean;
    administer: boolean;
    manage_users: boolean;
    security_settings: boolean;
  };
  /** The parts of this server that exist in this version */
  features: ("security_settings" | "zone_feed_key" | "rtsp_tunnel" | "alarm_audio")[];
  security: SecuritySettings & {
    /** The options the environment of the server fixes */
    locked?: string[];
  };
};

export type StudioLogin = {
  username: string;
  password: string;
};

export type StudioSessionList = {
  sessions: {
    id: string;
    created: string;
    last_seen: string;
    origin?: string;
    ip?: string;
    agent?: string;
    current: boolean;
  }[];
};

/** A session was opened (201), or the second factor is still needed (200 with totp_required) */
export type StudioSessionOpened = {
  expiresAt?: string;
  user?: AccountUser;
  totp_required?: true;
  challenge?: string;
  expires_in_s?: number;
};

export type StudioSessionState = {
  authenticated: boolean;
  user?: AccountUser;
  capabilities?: StudioCapabilities;
};

export type SystemEvent = Contracts.SystemEvent;

/** The latest sample (cpu, memory, temperatures, disks, network, uptime) and the samples before it */
export type SystemMetrics = {
  at_ms?: number;
  cpu?: {
    percent: number | null;
    cores: number;
    load: number[];
    /** The current speed of the first core, when the machine says it */
    mhz?: number;
    /** What the machine is (the board or the processor), as it says it */
    model?: string;
    /** The kind of core (for example Cortex-A76), when it is told by the part number */
    core_name?: string;
    /** The highest speed any core may reach */
    max_mhz?: number;
    /** Every core with its own load and speed, in the order of the machine */
    per_core?: {
      id: number;
      /** Busy share of this core since the sample before; null for the first sample */
      percent?: number | null;
      /** Its current speed */
      mhz?: number;
      /** The highest speed it may reach */
      max_mhz?: number;
    }[];
  };
  memory?: {
    total: number;
    used: number;
    available: number;
    swap_total: number;
    swap_used: number;
  };
  temperatures?: {
    name: string;
    celsius: number;
  }[];
  disks?: {
    mount: string;
    device: string;
    kind: "sd" | "usb" | "nvme" | "other";
    fs: string;
    total: number;
    used: number;
  }[];
  network?: {
    name: string;
    up: boolean;
    rx_bps: number | null;
    tx_bps: number | null;
    rx_bytes: number;
    tx_bytes: number;
  }[];
  uptime_s?: number;
  history: {
    t: number;
    cpu: number | null;
    memory: number;
    swap: number;
    temperature: number | null;
    rx_bps: number;
    tx_bps: number;
  }[];
};

export type SystemState = {
  mode: "armed" | "disarmed";
  /** The arming mode in force; present only while the arming modes are turned on (alarm.arming_modes), so a client that knows none ignores it and reads mode */
  arming_mode?: "disarmed" | "away" | "home" | "night";
  panel_sync?: PanelSync;
  revision: number;
  updated_at: string;
  nodes: {
    [key: string]: {
      node_id: string;
      /** Reported online and heard from recently */
      online: boolean;
      /** Silent for longer than ARMOR_NODE_STALE_AFTER_S */
      stale: boolean;
      timestamp_ms: number;
      lux: number | null;
      target_count: number;
      /** Where the node's own web panel is, as the node said itself in its information message; null until it has. Not stored, the node repeats it. */
      panel: {
        name: string;
        firmware: string;
        ip: string;
        port: number;
        /** The version of the contracts the node says its firmware was checked against; absent for a node that does not say it */
        contract?: string;
      } | null;
      /** The targets of the node's latest report, in the radar's own frame; empty until it reports and after a restart. `counted` is false inside an ignore zone. */
      targets?: {
        sensor_id: number;
        track_id: number;
        /** Sideways, millimetres */
        x_mm: number;
        /** Forward, millimetres */
        y_mm: number;
        speed_mm_s: number;
        counted: boolean;
      }[];
      alert_level: "normal" | "review" | "high";
    };
  };
};

export type SystemSummary = {
  service: string;
  version: string;
  /** The version of Node.js the server runs on */
  node: string;
  uptime_s: number;
  mode: "armed" | "disarmed";
  revision: number;
  mqtt: boolean;
  live_video: boolean;
  webhook: boolean;
  cameras_check_s: number;
  counts: {
    nodes: number;
    nodes_online: number;
    cameras: number;
    devices: number;
    devices_online: number;
    alarms_active: number;
    automations: number;
    users: number;
    events: number;
  };
  storage: {
    media_files: number;
    media_bytes: number;
    media_limit_bytes: number;
    disk: {
      free_bytes: number;
      total_bytes: number;
    } | null;
  };
  [key: string]: unknown;
};

export type TotpEnabled = {
  enabled: true;
  recovery_codes: string[];
};

export type TotpSetup = {
  secret: string;
  uri: string;
};

export type TotpState = {
  enabled: boolean;
  recovery_left: number;
  policy: "off" | "remote" | "always";
};

export type TrustedChallenge = {
  challenge: string;
  expires_in_s: number;
};

export type TrustedDevice = {
  id: string;
  user_id: string;
  name: string;
  created_at: string;
  last_used_at: string | null;
  username?: string;
};

export type TrustedDeviceList = {
  enabled: boolean;
  devices: TrustedDevice[];
};

export type UpdateBundlePlan = {
  /** What the install call names; good once */
  plan_id: string;
  name: string;
  /** Whether a program goes back to an older version */
  downgrade: boolean;
  /** Whether anything would be installed */
  installable: boolean;
  created: number;
  expires: number;
  components: {
    component: "server" | "studio" | "network" | "ai" | "voice" | "devops";
    /** The version on the machine; empty when the program is not installed */
    installed: string;
    /** The version in the file */
    version: string;
    action: "update" | "downgrade" | "current" | "not_installed";
    changes: string[];
  }[];
  /** The Android apps the file brings; absent when the maintenance helper is older */
  apps?: {
    app: "phone" | "watch";
    /** The version already held from an update file; empty when none */
    installed: string;
    version: string;
    version_code: number;
    /** Only update is put in place: an app never goes back to an older version */
    action: "update" | "current" | "older";
  }[];
};

export type UpdateBundleReport = {
  name: string;
  state: "installing" | "checking" | "restarting_helper" | "done" | "rolled_back" | "rollback_failed";
  error: string;
  detail: string;
  job_id?: string;
  started?: number;
  finished?: number;
  downgrade?: boolean;
  components: {
    component: string;
    from: string;
    to: string;
    state: "waiting" | "installing" | "installed" | "rolled_back" | "failed";
  }[];
  apps?: {
    app: "phone" | "watch";
    version: string;
    state: "waiting" | "installed" | "rolled_back" | "failed";
  }[];
};

export type UpdateBundleState = {
  enabled: boolean;
  /** Empty when it is on; otherwise switched_off, not_configured, not_answering, agent_switched_off or agent_too_old */
  reason: string;
  /** The largest file that is taken */
  max_bytes: number;
  busy: boolean;
  plan: UpdateBundlePlan | null;
  report: UpdateBundleReport | null;
  job: AgentReply | null;
};

export type UserChange = {
  username?: string;
  password?: string;
  role?: "admin" | "operator" | "viewer" | "panel";
  /** An administrator lets this user have a silent panic phrase (or takes it away, which also deletes the phrase). Only the user sets the phrase; the administrator never sees it. */
  panicPhraseAllowed?: boolean;
};

export type UserList = {
  users: (PublicUser & {
    current: boolean;
  })[];
  minPasswordLength: number;
};

export type VisionCounts = {
  /** Camera id -> line id -> the crossings counted so far */
  cameras: {
    [key: string]: {
      [key: string]: LineCount;
    };
  };
};

export type VisionTimeline = {
  /** Whether the setting vision.timeline is on */
  enabled: boolean;
  /** The days an entry is kept (vision.timeline_days) */
  days: number;
  items: VisionTimelineItem[];
};

export type VisionTimelineDeleted = {
  deleted: number;
};

export type VisionTimelineItem = {
  id: string;
  at: string;
  camera_id: string;
  /** alert: a zone of kind alert; detection: any other zone */
  level: "alert" | "detection";
  zone_id: string;
  zone_name: string;
  label: string;
  confidence?: number;
  /** The alarm this event raised, when it raised one */
  alarm_id?: string | null;
  /** The id of the evidence photo taken when it was seen (as in /api/v1/media), when there is one */
  snapshot_id?: string | null;
  /** The id of the evidence recording taken when it was seen, when there is one */
  clip_id?: string | null;
};

export type VoiceCommandResult = {
  accepted: boolean;
  executed: boolean;
  intent: string;
  outcome: "accepted" | "confirmation-needed" | "confirmation-refused" | "not-understood";
  speech: string;
  confirmation_token?: string;
  reason?: string;
  result?: {
    [key: string]: unknown;
  };
};

export type VoicePanicCheckReply = {
  ok: true;
};

export type VoiceStatus = {
  available: boolean;
};

export type VoiceTurn = {
  heard: string;
  reply: string;
  /** 16 kHz 16-bit mono PCM */
  audio?: string;
  /** Set by the server, to a request in the binary form, when the spoken answer was above its limit and was left out */
  audio_omitted?: "too_large";
  /** Only in the mode challenge of voice.silence_confirmation: the number the panel must show on its screen and the person must say; it is never in the spoken reply */
  challenge?: string;
};

/** The binary form of a spoken turn: meta (optional) and audio, see docs/CONTRACTS.md, Voice turn */
export type VoiceTurnForm = {
  meta?: VoiceTurnMeta;
  /** Raw 16 kHz 16-bit signed little-endian mono PCM, an even number of bytes */
  audio: string;
};

export type VoiceTurnMeta = {
  language: "en" | "es" | "de" | "fr" | "it" | "ja" | "zh" | "pt";
  encoding: "pcm_s16le";
  sample_rate: 16000;
  channels: 1;
  /** How the spoken answer comes back; base64 when absent */
  reply_audio?: "base64" | "binary" | "none";
};

export type VoiceWake = {
  /** True when the word ended in this chunk (two frames of 80 ms in a row over the threshold of its language) */
  wake: boolean;
  /** The phrase that was heard, or null */
  word: string | null;
  /** The best score of the frames of this chunk, 0 to 1 */
  score: number;
  /** The frames of 80 ms that were looked at */
  frames: number;
};

export type WireguardPeer = {
  name: string;
  /** The configuration file for the peer, with its private key */
  config: string;
  /** The same configuration as an SVG QR code */
  qr_svg: string;
};

export type ZoneFeedKey = {
  node_id: string;
  key: string;
  algorithm: "HMAC-SHA256";
};

export type ZoneLink = {
  device_id: string;
  node_id: string;
  zone_id: string;
};

export type ZoneLinks = {
  links: ZoneLink[];
};
