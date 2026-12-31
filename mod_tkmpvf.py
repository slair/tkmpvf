#!/usr/bin/python3 -u
# -*- coding: utf-8 -*-
from __future__ import annotations
from typing import Any, Callable, Dict, List, Optional, Union  # noqa:F401

C_WHITE = "#fff0c5"
C_RED = "#f03232"
C_RED1 = "#e06565"
C_GREEN = "#9cad00"
C_BLUE = "#299be6"
C_ORANGE = "#ffb30f"
C_CYAN = "#ffb30f"
C_MAGENTA = "#e83a94"
C_YELLOW = "#ffff00"
C_BLACK = "#36230b"
C_SELECTED = "#7f6b4c"

# ~ BG_NONE = "#cec0b7"
FG_NONE = C_BLACK  # "#36230b"
# mypy: disable-error-code="name-defined"
FP_FLAG_DIR = "/dev/shm/flags"  # nosec

import os
import re
import sys
import glob
import time
import random
import socket
import shutil
import gettext
import logging
import tempfile
import threading

NIGHT_LOOK = os.path.exists("/dev/shm/flags/tkmpvf-night-look")  # nosec

# ~ import traceback
import subprocess  # nosec
import configparser
import tkinter as tk

import psutil

from tkinter import ttk, messagebox
from datetime import datetime, timedelta
from threading import Thread

# ~ from tinytag import TinyTag
from subprocess import check_output  # nosec

# ~ # pylint:disable=E0611
from transliterate import translit  # , get_available_language_codes

# ~ from tkmessagebox import askyesno

# ~ get_available_language_codes()	 # без этого заменяются языки
import translit_pikabu_lp  # noqa добавляем свой язык
from num2t4ru import num2text  # , num2text_VP
from mod_monitors import enum_display_monitors
import mod_helpertk as htk
from mod_tools import CZFormatter, tp, stop  # noqa:F401

import mod_xdotool

try:
	from my_settings import (
		FASTER_KEYWORDS,
		BRIGHTER_KEYWORDS,
		add_brightness_list,
		dont_delete_list,
		no_hide_window_list,
	)
except ModuleNotFoundError:
	FASTER_KEYWORDS = tuple()  # type: ignore[assignment]
	BRIGHTER_KEYWORDS = tuple()  # type: ignore[assignment]
	add_brightness_list = tuple()  # type: ignore[assignment]
	dont_delete_list = tuple()  # type: ignore[assignment]

ope = os.path.exists
opj = os.path.join
tpc = time.perf_counter
_ = gettext.gettext

# taskbar height + window title height + window lower line
TBWT = 32 + 18 + 5

TS_PORT = 12987
WIN32 = sys.platform == "win32"
LINUX = sys.platform == "linux"
TMPDIR = tempfile.gettempdir()
MIN_ALPHA = 0.25
MAX_ALPHA = 0.75
DEFAULT_VOLUME = 100
DEFAULT_FONT_SIZE = 10
DEFAULT_FONT_FAMILY = "Ubuntu Condensed"
DEFAULT_FONT = (DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE, "normal")
DEFAULT_FONT_BOLD = (DEFAULT_FONT_FAMILY, DEFAULT_FONT_SIZE, "bold")
CHANGE_FOCUS = False
EXIT_CODE = -1
STOP_SCREENSAVER = False
SCREENSAVER_INTERVAL = 60.0
ACT_WINDOW = None
first_video = True
FPL_VIDEO = None
SOUND_DEVICE = 3
SD_VOLUME = 90

PULSE_SPEAKERS = "alsa_output.pci-0000_00_1b.0.analog-stereo"
PULSE_CS05 = "bluez_sink.1C_0D_E6_BA_CE_B5.a2dp_sink"
PULSE_TV = "alsa_output.pci-0000_01_00.1.hdmi-stereo"
PULSE_ALL = "all"

BG_NONE = os.environ.get("COL_SYSTEMBUTTONFACE", "gray85")

hide_cooldown = 4.0  # секунды

start_tpc = tpc()


def dp(*args):
	if _DEBUG:
		a1 = args[0]
		bl = ""
		if isinstance(a1, str):
			if a1[0] in "!><-+":
				bl = a1[0]
				# ~ na0 = a1[1:]
				# ~ args = (na0, *args[1:])
		print(bl + "\t%.2f\t" % (tpc() - start_tpc), *args)


VIDEO_EXT = (
	"*.mp4",
	"*.mkv",
	"*.avi",
	"*.webm",
	"*.m4v",
	"*.mov",
	"*.wmv",
	"*.dat",
	"*.3gp",
	"*.unknown_video",
)


def print_unsupported_platform_and_exit(rc=100):
	dp("Unknown platform - %r" % sys.platform)
	sys.exit(rc)


if WIN32:
	from ctypes import windll  # type:ignore[attr-defined]

	timeBeginPeriod = windll.winmm.timeBeginPeriod
	timeBeginPeriod(1)

PLAYER = "mpv"

if WIN32:
	PLAYER += ".exe"

# todo: убрать ahk, трэй бесится, слишком дорого ради одного send_key_to_player
ahk = None
# mypy: disable-error-code="import-not-found,arg-type,var-annotated"
if WIN32:
	from ahk import AHK  # pylint: disable=E0401
	from ahk.window import Window  # pylint: disable=E0401

	ahk = AHK()

video_folder = r"."


def getflag(flags, folder=None):
	flagnames = []
	if isinstance(flags, (list, tuple)):
		flagnames.extend(flags)
	elif isinstance(flags, str):
		flagnames.append(flags)
	else:
		loge("wrong type flags=%r", type(flags))

	for fn in flagnames:
		if folder:
			fp = opj(folder, fn)
		else:
			fp = fn

		if ope(fp):
			return True

	return False


dont_delete_flag = ("~~dont-delete~~", ".~~dont-delete~~", "֍ ~~dont-delete~~")
delete_flag = ("~~delete~~", ".~~delete~~", "֍ ~~delete~~")

# todo: brightness value from flag instead *
# ~ add_brightness_flag = "~~add-brightness-*-~~"
add_brightness_flag = ("~~add-brightness~~", ".~~add-brightness~~")

# todo: speed value from flag instead *
# ~ faster_speed_flag = "~~faster-speed-*-~~"
faster_speed_flag = ("~~faster-speed~~", ".~~faster-speed~~")


def isRunningFromSciTE() -> bool:
	p = psutil.Process(os.getppid())
	with p.oneshot():
		# ~ tp("p.name()=%r", p.name())
		if p.name() == "SciTE":
			return True
	return False


if isRunningFromSciTE():
	os.chdir("/home/slair/videos/_tg all")


cd = os.getcwd()
# ~ FASTER_SPEED = cd.endswith("_news")
FASTER_SPEED = False

ADD_BRIGHTNESS = any([a in cd for a in add_brightness_list])

NO_HIDE_WINDOW = any([a in cd for a in no_hide_window_list])

DONT_DELETE = False

IS_FOLDER_TG = False
IS_FOLDER_NEWS = False
IS_FOLDER_GAMES = False


BASE_TPL_VOLUME_DAY = 100
BASE_TPL_VOLUME_NIGHT = 90

BASE_TPL_VOLUME = BASE_TPL_VOLUME_DAY

TG_VOLUME = BASE_TPL_VOLUME
GAMES_VOLUME = BASE_TPL_VOLUME - 10
NEWS_VOLUME = BASE_TPL_VOLUME - 10
DEV_VOLUME = BASE_TPL_VOLUME + 10

D_VOLUMES = dict()


def set_volume():
	global BASE_TPL_VOLUME, TG_VOLUME, DEV_VOLUME, TPL_VOLUME, D_VOLUMES
	now = datetime.now().astimezone()
	if now.hour >= 21 or now.hour < 9:
		if BASE_TPL_VOLUME != BASE_TPL_VOLUME_NIGHT:
			BASE_TPL_VOLUME = BASE_TPL_VOLUME_NIGHT
		TG_VOLUME = BASE_TPL_VOLUME + 0
		DEV_VOLUME = BASE_TPL_VOLUME + 0
		TPL_VOLUME = BASE_TPL_VOLUME
	else:
		if BASE_TPL_VOLUME != BASE_TPL_VOLUME_DAY:
			BASE_TPL_VOLUME = BASE_TPL_VOLUME_DAY
		TG_VOLUME = BASE_TPL_VOLUME + 0
		DEV_VOLUME = BASE_TPL_VOLUME + 0
		TPL_VOLUME = BASE_TPL_VOLUME

	D_VOLUMES = {
		BASE_TPL_VOLUME - 10: (
			"·failarmy·",
			"·hài vô đối·",
			"·holic unknowns·",
			"·funniest animals ever·",
			"·unusualvideos·",
		),
		BASE_TPL_VOLUME - 0: (
			"·marmok·",
			"·eugenesagaz·",
			"·странное местечко·",
			"·kreosan ·",
		),
		BASE_TPL_VOLUME - 0: (
			"·kuplinov ► play·",
			"·alexander polyak·",
			"·vert dider·",
			"·доктор гнус·",
			"·береста·",
			"·центральное телевидение·",
			"·brain time·",
			"·the люди·",
			"·sndk·",
			"·большое путешествие·",
			"·файб·",
			"·geo·",
			"·point on the map точка на карте·",
			"·raychez·",
			"·japan source·",
			"·kugas travel·",
			"·зомби чез·",
			"·greengrass·",
			"·droider·",
			"·shorts [короткометражки] deeafilm·",
			"·крайм архив 🔍·",
			"·мастерская настроения·",
			"·woodmark·",
			"·loony·",
			"·история по чёрному·",
			"·the люди·",
			"·brain time·",
			"·sciencevideolab·",
			"·wtfакт·",
			"·geo·",
			"·парадокс·",
		),
	}


MONITOR_UP = 0
MONITOR_LEFT = 1
MONITOR_RIGHT = 2

if cd.endswith("/_tg all"):
	IS_FOLDER_TG = True
	TPL_VOLUME = TG_VOLUME

if cd.endswith("/_news"):
	IS_FOLDER_NEWS = True

if "/_dev" in cd:
	TPL_VOLUME = DEV_VOLUME

for item in dont_delete_list:
	if item in cd:
		DONT_DELETE = True
		break

cd_ = cd
while cd_:
	# ~ print(cd_)
	if getflag(delete_flag, cd_):
		DONT_DELETE = False
		tp(f"{delete_flag!r} found in {cd_!r} DONT_DELETE={DONT_DELETE!r}")
		break

	if getflag(dont_delete_flag, cd_):
		DONT_DELETE = True
		tp(
			f"{dont_delete_flag!r} found in {cd_!r} DONT_DELETE={DONT_DELETE!r}"
		)
		break

	last_cd = cd_
	cd_ = os.path.split(cd_)[0]
	if cd_ == last_cd:
		break

print("DONT_DELETE=%r" % DONT_DELETE)

if getflag(add_brightness_flag):
	ADD_BRIGHTNESS = True
if getflag(faster_speed_flag):
	FASTER_SPEED = True

TPL_PLAY_CMD = None
PLAYER_BINARY = shutil.which(PLAYER)
OSD_BIN = shutil.which("osd")

PID_FP = os.path.join(TMPDIR, os.path.basename(__file__) + ".pid")
EXIT_THREAD = False

_DEBUG = True

FNSEP = "(_!_)"  # FileName SEParator in ini file
FS_CHANGE_STEP = 3  # Font Size CHANGE STEP

sDURATION = "Время"
sDURATION_DESC = "Время ↑"
sDURATION_ASC = "Время ↓"

sFSIZE = "Размер"
sFSIZE_DESC = "Размер ↑"
sFSIZE_ASC = "Размер ↓"

sFN = "FN"
sFN_DESC = "FN ↑"
sFN_ASC = "FN ↓"

sTITLE = "Название"
sTITLE_DESC = "Название ↑"
sTITLE_ASC = "Название ↓"

REPINT_MSEC = 1000
MAX_TIME_TO_DIE = 15.0
TIME_TO_RENAME = 2.0
TIME_TO_START = 0.0
TIME_TO_EXIT = 7.0
PLAY_FINISHED = "play finished"
VIDEO_RENAMED = "video renamed"
PLAYING = "playing"
STOPPED = "stopped"

COLOR_RENAMED_FG_NORM = "#c01000"
COLOR_RENAMED_BG_NORM = "#ffa0a0"
if WIN32:
	COLOR_RENAMED_BG_NORM = os.environ.get(
		"COL_SYSTEMBUTTONFACE", "SystemButtonFace"
	)
elif LINUX:
	COLOR_RENAMED_BG_NORM = os.environ.get("COL_SYSTEMBUTTONFACE", "gray85")

COLOR_RENAMED_FG_FAILED = "#800000"
COLOR_RENAMED_BG_FAILED = "#ffff00"

COLOR_FG_TITLE = "#000080"
COLOR_BG_TITLE = "#808080"
if WIN32:
	COLOR_BG_TITLE = os.environ.get("COL_SYSTEMBUTTONFACE", "SystemButtonFace")
elif LINUX:
	COLOR_BG_TITLE = os.environ.get("COL_SYSTEMBUTTONFACE", "gray85")

PARTSEP = "·"

config = configparser.ConfigParser()
config["global"] = {}
config.my_changed = False  # type:ignore[attr-defined]
pid_fd = None

MY_FILE_NAME = os.path.abspath(__file__)
if os.path.islink(MY_FILE_NAME):
	MY_FILE_NAME = os.readlink(MY_FILE_NAME)
MY_FOLDER = os.path.dirname(MY_FILE_NAME)
MY_NAME = os.path.splitext(os.path.basename(MY_FILE_NAME))[0]


try:
	import saymod
	from saymod import (  # noqa: F401
		snd_play_queue,
		saymod_setup_log,
		say_with_queue,
		run_talk_server,
		# ~ say_mp_riat,
		snd_play_mp_riat,
	)

	saymod_setup_log(MY_NAME)
except ModuleNotFoundError:

	def donothing(*args, **kwargs):  # noqa
		dp("! donothing(", *args, kwargs, ")")

	snd_play_queue = saymod_setup_log = say_with_queue = run_talk_server = (
		donothing
	)


BASELOGFORMAT = "%(message)s"
BASEDTFORMAT = "%d.%m.%y %H:%M:%S"
FLN = "[%(levelname)9s %(asctime)s] %(funcName)s %(filename)s:%(lineno)d "
FLNC = "%(filename)s:%(lineno)d:%(levelname)9s %(asctime)s %(funcName)s\n"
logger = logging.getLogger(MY_NAME)
logger.setLevel(logging.DEBUG)
logd = logger.debug
logi = logger.info
logw = logger.warning
loge = logger.error
logc = logger.critical

console_output_handler = logging.StreamHandler(sys.stderr)
# ~ formatter = logging.Formatter(FLNC + BASELOGFORMAT, BASEDTFORMAT)
formatter = CZFormatter(FLNC + BASELOGFORMAT, BASEDTFORMAT)
console_output_handler.setFormatter(formatter)
logger.addHandler(console_output_handler)

LOG_FILE_NAME = opj(TMPDIR, MY_NAME + ".log")
if _DEBUG:
	tp("LOG_FILE_NAME = %r", LOG_FILE_NAME)

fh = logging.FileHandler(LOG_FILE_NAME, encoding="utf-8")
# ~ formatter = logging.Formatter(FLN + BASELOGFORMAT, BASEDTFORMAT)
formatter = CZFormatter(FLN + BASELOGFORMAT, BASEDTFORMAT)
fh.setFormatter(formatter)
logger.addHandler(fh)

ENV_HOME = os.environ.get("HOME", os.environ.get("USERPROFILE", None))
if ENV_HOME is None:
	loge("No HOME or USERPROFILE environment variable")

XDG_DATA_HOME = os.environ.get(
	"XDG_DATA_HOME",
	os.environ.get("APPDATA", opj(ENV_HOME, opj(".local", "share"))),
)  # type:ignore[arg-type]

MY_XDG_DATA_HOME = opj(XDG_DATA_HOME, MY_NAME)
if not os.path.exists(MY_XDG_DATA_HOME):
	logi("Create folder %r", MY_XDG_DATA_HOME)
	os.makedirs(MY_XDG_DATA_HOME)

XDG_CONFIG_HOME = os.environ.get(
	"XDG_CONFIG_HOME", os.environ.get("LOCALAPPDATA", opj(ENV_HOME, ".config"))
)  # type:ignore[arg-type]

MY_XDG_CONFIG_HOME = opj(XDG_CONFIG_HOME, MY_NAME)
if not os.path.exists(MY_XDG_CONFIG_HOME):
	logi("Create folder %r", MY_XDG_CONFIG_HOME)
	os.makedirs(MY_XDG_CONFIG_HOME)

CONFIG_FILE_PATH = opj(MY_XDG_CONFIG_HOME, MY_NAME + ".ini")

SND_FOLDER = opj(ENV_HOME, "share", "sounds")  # type:ignore[arg-type]
SND_CLICK = opj(SND_FOLDER, "click-06.wav")
SND_DRUM = opj(SND_FOLDER, "drum.wav")

# fp: кэш, чтобы не сканировать файлы каждый раз
dur_cache = dict()  # type:ignore[var-annotated]
dur_cache_changed = False

DUR_CACHE_FOLDER = opj(ENV_HOME, ".cache", MY_NAME)
if not ope(DUR_CACHE_FOLDER):
	logi("Create folder %r", DUR_CACHE_FOLDER)
	os.makedirs(DUR_CACHE_FOLDER)

DUR_CACHE_FN = "dur-cache.txt"
DUR_CACHE_FP = opj(DUR_CACHE_FOLDER, DUR_CACHE_FN)

MAX_DURATION = 7 * 24 * 60 * 60  # неделя в секундах

if WIN32:
	mi_bin = shutil.which("MediaInfo.exe")
elif LINUX:
	mi_bin = shutil.which("mediainfo")
else:
	mi_bin = None

if not mi_bin:
	dp("! MediaInfo not found!")
	sys.exit(100)

run_talk_server()

logd("IS_FOLDER_TG=%r", IS_FOLDER_TG)


FP_MY_ITEMS = dict()
NEED_RESTART = False


def init_restart():
	for name, module in sys.modules.items():
		if hasattr(module, "__file__") and module.__file__:
			fp = module.__file__
			if WIN32:
				if not fp.lower().startswith(r"c:\apps\python313"):
					FP_MY_ITEMS[fp] = -1
			else:
				if not fp.startswith("/usr/lib"):
					FP_MY_ITEMS[fp] = -1

	for k in FP_MY_ITEMS:
		FP_MY_ITEMS[k] = os.path.getmtime(k)  # type:ignore[assignment]
		logd("k=%r, %r", k, FP_MY_ITEMS[k])


def check_for_restart():
	global NEED_RESTART
	for k, v in FP_MY_ITEMS.items():
		if os.path.getmtime(k) != v:
			logd("< CHANGED %r", k)
			NEED_RESTART = True
			break

	return NEED_RESTART


def do_restart():
	# Сбрасываем буферы вывода, чтобы ничего не потерялось при exec
	sys.stdout.flush()
	sys.stderr.flush()

	if WIN32:
		# На Windows os.execv НЕ заменяет процесс, а спавнит новый и оставляет старый.
		# Поэтому запускаем отдельный процесс и убиваем текущий.
		if getattr(sys, "frozen", False):
			# Для собранного exe (PyInstaller и т.п.)
			args = sys.argv
		else:
			# Обычный запуск: python script.py arg1 arg2...
			args = [sys.executable] + sys.argv

		subprocess.Popen(  # nosec
			args,
			cwd=os.getcwd(),
			creationflags=subprocess.DETACHED_PROCESS  # type:ignore[attr-defined]
			| subprocess.CREATE_NEW_PROCESS_GROUP,  # type:ignore[attr-defined]
			close_fds=True,
			stdin=subprocess.DEVNULL,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
		)
		os._exit(0)  # Жёсткий выход, чтобы не сработали atexit / finally
	else:
		# Unix (Linux/macOS): execv заменяет текущий процесс, PID сохраняется.
		if getattr(sys, "frozen", False):
			os.execv(sys.executable, sys.argv)  # nosec
		else:
			os.execv(sys.executable, [sys.executable] + sys.argv)  # nosec


def save_cache(fp: str, cache: dict, datasep: str = "|"):
	global dur_cache_changed
	if not dur_cache_changed:
		return

	with open(fp, "w", encoding="utf-8", newline="\n") as handle:
		logi("Dumping %d items to %r", len(cache), fp)
		# ~ json.dump(cache, handle, ensure_ascii=False, indent=4)
		res = ""
		for k, v in cache.items():
			res += "%s%s%s\n" % (k, datasep, v)
		handle.write(res)
		dur_cache_changed = False


def load_cache(fp: str, datasep: str = "|") -> dict:
	global dur_cache_changed
	with open(fp, "r", encoding="utf-8", newline="\n") as handle:
		# ~ res = json.load(handle)
		res = dict()
		fc = handle.read()
		for line in fc.split("\n"):
			data = line.split(datasep)
			if data[0]:
				res[data[0]] = float(data[1])
		logi("Read %d items from %r", len(res), fp)
		dur_cache_changed = False
	return res


def fix2title(s: str) -> str:
	res = s.replace("\r", " ")
	res = res.replace("\n", " ")
	res = res.replace("\t", " ")
	while "  " in res:
		res = res.replace("  ", " ")
	return res


def get_duration(fp) -> tuple[Any, int]:
	# ~ global dur_cache, dur_cache_changed
	global dur_cache_changed
	if ope(fp):
		fstat = os.stat(fp)
		cfp = "%s %s %s %s" % (
			fp,
			fstat.st_size,
			fstat.st_ctime,
			fstat.st_mtime,
		)
		if cfp in dur_cache:
			duration = dur_cache[cfp]
		else:
			if WIN32:
				si = subprocess.STARTUPINFO()  # type:ignore[attr-defined]
				si.dwFlags |= subprocess.STARTF_USESHOWWINDOW  # type:ignore[attr-defined]
				# si.wShowWindow = subprocess.SW_HIDE # default
				try:
					sduration = str(
						check_output(
							f'"{mi_bin}" --Inform="Video;%Duration%" "{fp}"',
							shell=False,
							startupinfo=si,
						),  # nosec
						encoding="utf-8",
					)

					if "." in sduration:
						duration = int(sduration.split(".", maxsplit=1)[0])
					else:
						duration = int(sduration)

					duration /= 1000

					if duration > MAX_DURATION:
						logw(
							"Wrong duration=%r, fp=%r changed to %r",
							duration,
							fp,
							0,
						)
						duration = 0

					dur_cache[cfp] = duration
					if not dur_cache_changed:
						dur_cache_changed = True
				except ValueError as e:
					loge("fp=%r, e=%r", fp, e)
					duration = 0
					logw("Cant get fp=%r duration, changed to %r", fp, 0)

			elif LINUX:
				try:
					sduration = str(
						check_output(
							f'"{mi_bin}" --Inform="Video;%Duration%" \'{fp}\'',
							shell=True,
						),  # nosec
						encoding="utf-8",
					)
					# ~ , shell=False, startupinfo=si))  # nosec

					if "." in sduration:
						duration = int(sduration.split(".", maxsplit=1)[0])
					else:
						duration = int(sduration)

					duration /= 1000

					if duration > MAX_DURATION:
						logw(
							"Wrong duration=%r, fp=%r changed to %r",
							duration,
							fp,
							0,
						)
						duration = 0

					dur_cache[cfp] = duration
					if not dur_cache_changed:
						dur_cache_changed = True
				except subprocess.CalledProcessError as e:
					loge("fp=%r, e=%r", fp, e)
					duration = 0
					logw("Cant get fp=%r duration, changed to %r", fp, 0)
				except ValueError as e:
					loge("fp=%r, e=%r", fp, e)
					duration = 0
					logw("Cant get fp=%r duration, changed to %r", fp, 0)

		return duration, 0

	return 0, 0


logi("Starting ")
"""logd(
	"add_brightness=%r, add_brightness_list=%r",
	ADD_BRIGHTNESS,
	add_brightness_list,
)
logd("DONT_DELETE=%r, DONT_DELETE_list=%r", DONT_DELETE, dont_delete_list)
"""


def create_pid_file():
	pass


def del_pid_file():
	if os.path.exists(PID_FP):
		if pid_fd:
			pid_fd.close()
		try:
			os.unlink(PID_FP)
			logd("Deleted %r", PID_FP)
		except PermissionError as e:
			logw("Deleting %r failed. %r", PID_FP, e)


def my_excepthook(excType, excValue, tb):
	# ~ for arg in args:
	# ~ logd("type(arg)=%r, arg=%r", type(arg), arg)

	if excType.__name__ == "KeyboardInterrupt":
		print("Ctrl+C pressed")
	else:
		logc("Logging an uncaught exception", exc_info=(excType, excValue, tb))
		# ~ say("^упс, мы уп^али!", narrator=random.choice(NARRATORS))  # nosec

	del_pid_file()
	EXIT()


def TKINTERERROR(
	_tkinterLibrary, errorClass, finalErrorMessage, _tracebackObject
):
	# ~ print(
	# ~ "\n"
	# ~ + str(errorClass)
	# ~ + ":\n"
	# ~ + traceback.format_exc()
	# ~ + "\n"
	# ~ + str(finalErrorMessage)
	# ~ + "\n"
	# ~ )
	# ~ import pdb; pdb.post_mortem(tracebackObject)
	logc(
		"Logging an uncaught Tk exception in %r",
		_tkinterLibrary,
		exc_info=(errorClass, finalErrorMessage, _tracebackObject),
	)
	del_pid_file()
	EXIT()


sys.excepthook = my_excepthook
# ~ tk.Tk.report_callback_exception = my_tk_excepthook
tk.Tk.report_callback_exception = TKINTERERROR  # type: ignore[assignment]


def load_config():
	if os.path.exists(CONFIG_FILE_PATH):
		logi("Reading %r", CONFIG_FILE_PATH)
		config.read(CONFIG_FILE_PATH, encoding="utf-8")
	else:
		logw("File %r not found", CONFIG_FILE_PATH)
	config.my_changed = False  # type:ignore[attr-defined]


def save_config():
	if config.my_changed:  # type:ignore[attr-defined]
		with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as f:
			logi("Writing %r", CONFIG_FILE_PATH)
			config.write(f)
		config.my_changed = False  # type:ignore[attr-defined]


def change_config(section, option, value):
	if not isinstance(value, str):
		value = str(value)

	old_value = config[section].get(option)
	if old_value != value:
		logd(
			"Change [%r][%r] from %r to %r", section, option, old_value, value
		)

		config[section][option] = value
		config.my_changed = True  # type:ignore[attr-defined]
	return config.my_changed  # type:ignore[attr-defined]


def all_children(wid):
	_list = wid.winfo_children()

	for item in _list:
		if item.winfo_children():
			_list.extend(item.winfo_children())

	return _list


def mod_color(color, val):
	r = int(color[1:3], 16) + val
	g = int(color[3:5], 16) + val
	b = int(color[5:7], 16) + val
	if r > 255:
		r = 255  # noqa
	if g > 255:
		g = 255  # noqa
	if b > 255:
		b = 255  # noqa
	return "#%x%x%x" % (r, g, b)


def lighter(color, val=16):
	return mod_color(color, val)


def darker(color, val=16):
	return mod_color(color, -val)


def sizeof_fmt(num):
	for x in ["B ", "kB", "MB", "GB", "TB"]:
		if num < 1024.0:
			return "%3.1f %s" % (num, x)
		num /= 1024.0


def untranslit_word(w):
	# ~ r = translit(w, "ru")
	r = translit(w, "pikabu.ru")
	return r


def untranslit(s):
	_res = []
	words = s.split()
	for word in words:
		_res.append(untranslit_word(word))
	res = " ".join(_res)
	if res:
		return res[0].upper() + res[1:]
	else:
		return res


serverSocket = None


def already_running(
	UDP_PORT: int, log: Union[Callable, None] = None
) -> Union[bool, None]:
	res = None
	if WIN32:
		import win32event  # pylint: disable=E0401
		import win32api  # pylint: disable=E0401
		from winerror import ERROR_ALREADY_EXISTS  # pylint: disable=E0401

		mutex = win32event.CreateMutex(None, False, MY_NAME)  # noqa:F841
		last_error = win32api.GetLastError()
		if last_error == ERROR_ALREADY_EXISTS:
			res = True

	elif LINUX:
		global serverSocket
		serverSocket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
		try:
			serverSocket.bind(("", UDP_PORT))
			res = False
		except OSError as e:
			if e.errno == 98:
				res = True
			else:
				if log:
					log("e=%s" % e)
				res = False
	else:
		raise NotImplementedError("Unknown platform %r" % sys.platform)

	return res


def get_video_title(s):
	if os.sep in s:
		s = os.path.basename(s)

	# ~ s = strip_above_0xffff(s)

	if "Й" in s:
		s = s.replace("Й", "Й")
	if "й" in s:
		s = s.replace("й", "й")

	ls = s.lower()
	if (
		ls.endswith(".mp4")
		or ls.endswith(".avi")
		or ls.endswith(".mov")
		or ls.endswith(".mkv")
		or ls.endswith(".m4v")
		or ls.endswith(".dat")
	):
		s = s[:-4]
	elif ls.endswith(".webm"):
		s = s[:-5]
	elif ls.endswith(".unknown_video"):
		s = s[:-14]

	if " - " in s:
		s = s.replace(" - ", "\n")

	if " _ " in s:
		s = s.replace(" _ ", "\n")

	if "_" in s:
		s = s.replace("_", " ")

	s = re.sub(" +", " ", s)

	if "." in s:
		s = s.replace(".", " ")

	s = s.strip()

	channel = None
	dt = None

	if s.count(PARTSEP) == 3:
		dt, channel, title, _ = s.split(PARTSEP)
		title = re.sub(r"(?<=\d)[_](?=\d)", ":", title)

	elif s.count(PARTSEP) == 2:
		_na = "NA"
		dt, title, _ = s.split(PARTSEP)
		title = re.sub(r"(?<=\d)[_](?=\d)", ":", title)
		# ~ loge("\n! s=%r, dt=%r, title=%r", s, dt, title)
		_pnap = PARTSEP + _na + PARTSEP
		if title == _na and s.startswith(_pnap):
			title = s[len(_pnap) :].strip()
		elif title == "NA":
			title = _

		# ~ loge("\n< s=%r, dt=%r, title=%r", s, dt, title)

	elif s.count(PARTSEP) == 1:
		dt, title = s.split(PARTSEP)
		if " " in dt:
			title = dt
		else:
			title = title[: title.rfind(".")]
			if title.split()[-1].isdigit():
				title = title[: title.rfind(" ")]

	else:
		title = s

	if title.endswith("yapfiles ru") and title != "yapfiles ru":
		title = untranslit(title[:-11])

	if channel and channel not in ("NA",):
		return channel + "\n" + title

	if title.strip() == "":
		title = f"<без названия>   {dt}"

	return title


ann_prefixes = (
	"Найдено",
	"Обнаружено",
	"Будем смотреть",
	"Тут подвезли",
	"Позырим, что нового",
	"Ух т^ыы!",
	"Ч^о тут у нас?",
)
ann_suffixes = (
	("вид^ос", "вид^оса", "вид^осов"),
	("ролик", "ролика", "роликов"),
	("видео", "видео", "видео"),
)
narrators = ("Aleksandr", "Artemiy", "Elena", "Irina", "Pavel")


def duration_fmt(duration):
	dur_sec = duration[0]

	# ~ if dur_sec > 1000000000000:
	# ~ sys.exit()

	try:
		res = str(timedelta(seconds=dur_sec))
	except Exception as e:
		loge("duration=%r, dur_sec=%r", duration, dur_sec, exc_info=e)
		return "n/a"

	if "." in res:
		res = res.split(".", maxsplit=1)[0]

	if res.startswith("0:"):
		res = res[2:]

	if res.startswith("00:"):
		res = res[3:]

	return res


def td2words(td_object):
	if not isinstance(td_object, timedelta):
		return td_object

	seconds = int(td_object.total_seconds())
	if seconds < 0:
		seconds = abs(seconds)
	periods = [
		(("год", "года", "лет"), 60 * 60 * 24 * 365, "m"),
		(("месяц", "месяца", "месяцев"), 60 * 60 * 24 * 30, "m"),
		(("день", "дня", "дней"), 60 * 60 * 24, "m"),
		(("час", "час^а", "часов"), 60 * 60, "m"),
		(("минута", "минуты", "минут"), 60, "f"),
		(("секунда", "секунды", "секунд"), 1, "f"),
	]

	strings = []
	for period_name, period_seconds, gender in periods:
		if seconds >= period_seconds:
			period_value, seconds = divmod(seconds, period_seconds)
			period_value_str = num2text(period_value, (period_name, gender))
			strings.append("%s" % period_value_str)
	if strings:
		return " ".join(strings)
	else:
		return ""


def get_pids_by_fn(fn):
	res = []
	proc_iter = psutil.process_iter(attrs=["pid", "name", "cmdline"])
	for p in proc_iter:
		if p.info["cmdline"] and fn in p.info["cmdline"]:
			res.append(p.pid)
	return res


def do_command(_cmd, _enc=None, _errors="strict"):
	if isinstance(_cmd, list):
		sp_cmd = " ".join(_cmd)
	elif isinstance(_cmd, tuple):
		sp_cmd = " ".join(_cmd)
	else:
		sp_cmd = _cmd

	enc = None
	if _enc is None:
		if WIN32:
			enc = "cp866"
		elif LINUX:
			enc = "utf-8"
	else:
		enc = _enc

	try:
		logd("cmd = %r", sp_cmd)  # noqa: E701
	except NameError:
		pass  # noqa: E701

	if not isinstance(sp_cmd, str):
		print("!", "sp_cmd (%r) is not string!!!" % sp_cmd)

	p = subprocess.Popen(
		sp_cmd,
		shell=True,  # nosec
		stdin=subprocess.PIPE,
		stdout=subprocess.PIPE,
		stderr=subprocess.PIPE,
	)

	child_stdout, child_stderr = p.communicate()
	lines = str(child_stdout, enc, errors=_errors).split("\n")
	errlines = str(child_stderr, enc, errors=_errors).split("\n")

	lines = [line.strip() for line in lines if line.strip()]
	errlines = [line.strip() for line in errlines if line.strip()]

	try:
		logd(  # noqa: E701
			"stdout %r line(s), stderr %r line(s), exitcode = %r",
			len(lines),
			len(errlines),
			p.returncode,
		)
	except NameError:
		pass  # noqa: E701

	return lines, errlines, p.returncode


"""~ def do_command_bg(cmd):
	proc = None
	if WIN32:
		bshell = False
		proc = subprocess.Popen(
			cmd,
			shell=bshell,
			stdin=subprocess.PIPE,  # nosec
			stdout=subprocess.PIPE,
			stderr=subprocess.PIPE,
		)
	elif LINUX:
		bshell = True
		# ~ proc = subprocess.Popen(cmd + ">> /tmp/mpv.log 2>&1 &", shell=bshell)  # nosec  # pylint: disable=
		proc = subprocess.Popen(cmd + ">> /dev/null 2>&1 &", shell=bshell)  # nosec  # pylint: disable=
	else:
		print_unsupported_platform_and_exit()
	return proc ~"""


class Splash(tk.Frame):
	window_width = 512
	window_height = 128
	working = True

	def __init__(self, master=None):
		super().__init__(master)
		self.master = master
		self.pack(side="top", fill=tk.BOTH, expand=True)
		self._title = "Загрузка...    "
		self.master.title(self._title)  # type:ignore[attr-defined]

		self.master.bind("<KeyPress>", self.on_keypress)
		self.bind("<KeyPress>", self.on_keypress)

		self.l_fn = tk.Label(
			self.master,
			text="<filename>",
			height=3,
			font=DEFAULT_FONT,
		)
		self.l_fn.bind(
			"<Configure>",
			lambda e: self.l_fn.config(wraplength=self.l_fn.winfo_width()),
		)
		self.l_fn.pack(
			side="top", fill=tk.BOTH, expand=True, ipadx=4, ipady=2, padx=4
		)

		self.l_progress = tk.Label(self.master, text="<progress>")
		self.l_progress.pack(
			side="bottom", fill=tk.BOTH, expand=True, ipadx=4, ipady=2
		)

		self.pb = ttk.Progressbar(
			self.master, orient=tk.HORIZONTAL, length=100, mode="determinate"
		)
		self.pb.pack(side="bottom", fill="x", expand=False, padx=4)

		# ~ xpos = (self.master.winfo_screenwidth() - self.window_width) // 2
		# ~ ypos = (self.master.winfo_screenheight() - self.window_height) // 2
		# ~ self.master.geometry("%sx%s+%s+%s" % (
		# ~ self.window_width, self.window_height, xpos, ypos))
		htk.random_appearance(
			self.master, win_size=(self.window_width, self.window_height)
		)

	def on_keypress(self, e):
		if e.keysym == "Escape":
			self.working = False
			htk.random_disappearance(self.master)
			say_with_queue(
				"Гасим проигрыватель", ad=SOUND_DEVICE, mpv_volume=SD_VOLUME
			)
			snd_play_mp_riat("squeezing-toy.wav")
			self.master.destroy()

	def close(self):
		if not getattr(self, "destroyed", False):
			self.destroyed = True
			logd("! destroying splash=%r", self)
			# ~ say_mp_riat("Гасим проигрыватель")
			self.master.destroy()
		else:
			logd("! splash=%r already destroyed", self)


def EXIT(rc=0, _actions: str = ""):
	# done: Сохранение настроек
	save_config()
	save_cache(DUR_CACHE_FP, dur_cache)

	# fp: wait for all threads to complete
	THREAD_KILL_SEC = 2
	# ~ EXIT_THREAD = True
	saymod.TS_ACTIVE = False
	st = tpc()
	threads = threading.enumerate()
	while not threads or len(threads) > 1:
		threads = threading.enumerate()
		logd("%r", " ".join(t.name for t in threads))
		if tpc() - st > THREAD_KILL_SEC:
			break

		time.sleep(0.1)

	if EXIT_CODE != -1:
		logd("Меняем rc=%r <- EXIT_CODE=%r", rc, EXIT_CODE)
		rc = EXIT_CODE

	logi("Exiting rc=%r\n\n\n", rc)
	sys.exit(rc)
	# ~ mypid = os.getpid()
	# ~ logi("mypid=%r", mypid)


def get_random_color():
	if _DEBUG:
		r = random.randint(0, 255) // 16 * 16  # nosec
		g = random.randint(0, 255) // 16 * 16  # nosec
		b = random.randint(0, 255) // 16 * 16  # nosec
		return "#%02x%02x%02x" % (r, g, b)
	else:
		return None


"""~ def fix_filename(fn: str) -> str:
	res = fn
	escape_chars = "!'()"
	changed = None

	for c in escape_chars:
		if c in res:
			# ~ res = res.replace(c, "\\" + c)
			res = res.replace(c, "")
			changed = True

	if changed:
		logd("%r -> %r", fn, res)
		try:
			os.rename(fn, res)
		except FileNotFoundError:
			return fn
	return res ~"""


def wait_for_said(_cb=None):
	q = os.listdir(saymod.TS_QUEUE_FOLDER)
	while q:
		# ~ logd("\n>>>>> Waiting os.listdir(saymod.TS_QUEUE_FOLDER)=%r", q)
		if _cb:
			_cb()
		time.sleep(0.1)
		q = os.listdir(saymod.TS_QUEUE_FOLDER)
		if not saymod.TS_ACTIVE:
			break

	while saymod.TS_BUSY:
		logd("\n>>>>> Waiting saymod.TS_BUSY=%r", saymod.TS_BUSY)
		if _cb:
			_cb()
		time.sleep(0.1)
		if not saymod.TS_ACTIVE:
			break


def on_start_video(fp):
	global FASTER_SPEED, ADD_BRIGHTNESS
	# ~ stop("fp=%r", fp)
	fpl = fp.lower()
	global FPL_VIDEO
	FPL_VIDEO = fpl

	ADD_BRIGHTNESS = any([a in cd for a in add_brightness_list])

	for kw in FASTER_KEYWORDS:
		if kw in fpl:
			FASTER_SPEED = True
			break

	for kw in BRIGHTER_KEYWORDS:
		if kw in fpl:
			ADD_BRIGHTNESS = True
			break

	logd(
		"ADD_BRIGHTNESS=%r, FASTER_SPEED=%r, cd=%r",
		ADD_BRIGHTNESS,
		FASTER_SPEED,
		cd,
	)

	focus_store()


def riat(func):
	def wrapper(*args, **kwargs):
		thr = Thread(target=func, args=args, kwargs=kwargs)
		thr.start()

	return wrapper


@riat
def delay_send_keys(
	pid: int, first_sequence: list | tuple, second_sequence: list | tuple
):
	global first_video

	seq_sleep = 0.2
	big_sleep = 2.0
	player_classes = ("mpv", "vdpau.mpv", "gl.mpv")

	def send_sequence(sequence, window_id):
		for k in sequence:
			time.sleep(seq_sleep)
			if k == "ctrl+alt+right":
				_cmd = ["winmove.py", "--right", "--id", window_id]
			elif k == "ctrl+alt+left":
				_cmd = ["winmove.py", "--left", "--id", window_id]
			elif k == "ctrl+alt+up":
				_cmd = ["winmove.py", "--up", "--id", window_id]
			elif k == "ctrl+alt+down":
				_cmd = ["winmove.py", "--down", "--id", window_id]
			elif k == "Sleep":
				_cmd = [
					"winmove.py",
					"--next-monitor-center",
					"--id",
					window_id,
				]
			else:
				_cmd = ["xdotool", "key", "--window", window_id, k]
			logd("starting _cmd=%r", _cmd)
			subprocess.run(_cmd)  # nosec
			logd("finished _cmd=%r", _cmd)

	sMPV_WINDOW = get_active_window_wmctrl_by_class(player_classes)
	count = 10
	while not sMPV_WINDOW:
		if first_video:
			time.sleep(big_sleep)
		else:
			time.sleep(0.5)
		sMPV_WINDOW = get_active_window_wmctrl_by_class(player_classes)
		count -= 1
		logd("> count=%r, sMPV_WINDOW=%r", count, sMPV_WINDOW)
		if count < 0:
			break

	if sMPV_WINDOW:
		send_sequence(first_sequence, sMPV_WINDOW)

		if first_video:
			time.sleep(big_sleep)
			first_video = False
		else:
			time.sleep(seq_sleep)

		sMPV_WINDOW = get_active_window_wmctrl_by_class(player_classes)
		if sMPV_WINDOW:
			send_sequence(second_sequence, sMPV_WINDOW)
		else:
			logd("Не нашли окно sMPV_WINDOW=%r pid=%r", sMPV_WINDOW, pid)
	else:
		logd("Не нашли окно sMPV_WINDOW=%r pid=%r", sMPV_WINDOW, pid)


def focus_store():
	global ACT_WINDOW
	ACT_WINDOW, WMCLASS, WMNAME = None, None, None
	# ~ gaw = get_active_window()
	# ~ logd("gaw=%r", gaw)
	# ~ if gaw:
	# ~ ACT_WINDOW = gaw

	if CHANGE_FOCUS:
		gaw = get_active_window()
		if gaw:
			ACT_WINDOW = gaw
	logd(
		"\n! CHANGE_FOCUS=%r, ACT_WINDOW=%r, WMCLASS=%r, WMNAME=%r",
		CHANGE_FOCUS,
		ACT_WINDOW,
		WMCLASS,
		WMNAME,
	)


def focus_restore(force=False):
	if not CHANGE_FOCUS and not force:
		logd(
			"\n< смена фокуса отключена "
			"CHANGE_FOCUS=%r ACT_WINDOW=%r force=%r",
			CHANGE_FOCUS,
			ACT_WINDOW,
			force,
		)
		return

	if ACT_WINDOW:
		logd(
			"\n! активируем ACT_WINDOW=%r, WMCLASS=%r, WMNAME=%r",
			ACT_WINDOW,
			WMCLASS,
			WMNAME,
		)
		time.sleep(1)
		subprocess.run(  # nosec
			[
				"xdotool",
				"windowactivate",
				"--sync",
				ACT_WINDOW,
			]
		)
	else:
		logd("\n! нечего активировать ACT_WINDOW=%r", ACT_WINDOW)


def on_video_started(pid: int, i_fullscreen=False):
	logd("\n< i_fullscreen=%r", i_fullscreen)
	global FASTER_SPEED, ADD_BRIGHTNESS
	FASTER_SPEED = False
	ADD_BRIGHTNESS = False

	focus_restore()

	fs = []
	ss = []

	logd(
		"\n>>>IS_FOLDER_TG=%r"
		"\n>>>IS_FOLDER_NEWS=%r"
		"\n>>>IS_FOLDER_GAMES=%r"
		"\n>>>>FPL_VIDEO=%r",
		IS_FOLDER_TG,
		IS_FOLDER_NEWS,
		IS_FOLDER_GAMES,
		FPL_VIDEO,
	)

	if not i_fullscreen:  # noqa
		if NIGHT_LOOK:
			fs.append("F5")

		fs.append("space")
		# ~ fs.append("f")
		fs.append("ctrl+alt+right")

		if NIGHT_LOOK:
			fs.append("ctrl+alt+right")
			fs.append("Sleep")

		ss.append("space")
		ss.append("ctrl+alt+down")

	opbl = os.path.basename(FPL_VIDEO).lower()
	if (
		IS_FOLDER_NEWS
		and FPL_VIDEO
		and (
			"информатор" in opbl or "информер" in opbl or "saintsshow" in opbl
		)
	):
		fs.append("o")

	# todo: окно двигать надо через WID
	delay_send_keys(pid, fs, ss)

	focus_restore()


def get_wm_class_name(wid):
	wmclass, wmname = None, None
	try:
		result = subprocess.run(  # nosec
			["/usr/bin/xprop", "-id", wid], capture_output=True, text=True
		)
		for line in result.stdout.split("\n"):
			line = line.strip()
			if not line:
				continue

			if line.startswith("\x1b["):
				continue
			elif line.startswith("WM_CLASS(STRING) ="):
				_hernya, wmclass = line.split("=", maxsplit=1)
				wmclass = (
					wmclass.replace(", ", ".").strip('" ').replace('"."', ".")
				)
			elif line.startswith("WM_NAME(STRING) ="):
				_hernya, wmname = line.split("=", maxsplit=1)
				wmname = wmname.strip('" ')
			# ~ else:
			# ~ logd("line=%r", line)
		return wmclass, wmname
	except Exception as e:
		loge("Получить имена окна через xprop e=%r", e, exc_info=e)
		return wmclass, wmname


def get_active_window_xdotool():
	"""Получить ID активного окна через xdotool"""
	try:
		result = subprocess.run(  # nosec
			["/usr/bin/xdotool", "getactivewindow"],
			capture_output=True,
			text=True,
		)
		return result.stdout.strip()
	except Exception as e:
		loge("Получить ID активного окна через xdotool", exc_info=e)
		return None


def get_active_window_xdotool_by_pid(pid: int):
	try:
		result = subprocess.run(  # nosec
			["/usr/bin/xdotool", "search", "--pid", f"{pid}"],
			capture_output=True,
			text=True,
		)
		return result.stdout.strip()
	except Exception as e:
		loge("Получить ID активного окна через xdotool", exc_info=e)
		return None


def get_active_window_wmctrl_by_class(c: str | tuple):
	try:
		if not isinstance(c, (list, tuple)):
			tc = (c,)
		else:
			tc = c

		data = None
		result = subprocess.run(  # nosec
			["/usr/bin/wmctrl", "-lx"],
			capture_output=True,
			text=True,
		)
		data = result.stdout.strip().splitlines()

		if data:
			for item in tc:
				for line in data:
					iline = line.split(maxsplit=3)
					# ~ logd("item=%r, iline=%r", item, iline)
					if item == iline[2]:
						return iline[0]

		# ~ if res and "\n" in res:
		# ~ res = res.rsplit("\n", maxsplit=1)[1]

	except Exception as e:
		loge("Получить ID активного окна через wmctrl", exc_info=e)
	return None


def get_active_window_xdotool_by_class(c: str | tuple):
	if not isinstance(c, (list, tuple)):
		tc = (c,)
	else:
		tc = c

	res = None
	for item in tc:
		try:
			result = subprocess.run(  # nosec
				["/usr/bin/xdotool", "search", "--class", f"{item}"],
				capture_output=True,
				text=True,
			)
			res = result.stdout.strip()
			logd("Ищем item=%r, res=%r", item, res)
			if res:
				break

		except Exception as e:
			loge("Получить ID активного окна через xdotool", exc_info=e)

	if res and "\n" in res:
		res = res.rsplit("\n", maxsplit=1)[1]

	return res


MY_WINDOW_ID = None


def get_active_window():
	res = get_active_window_xdotool()
	global WMCLASS, WMNAME
	WMCLASS, WMNAME = None, None
	if res:
		WMCLASS, WMNAME = get_wm_class_name(res)

	try:
		ires = int(res)
	except Exception:
		logd("\n!Косяк int(res=%r)", res)
		return None

	logd(
		"\n< ires=%r(0x%08x), MY_WINDOW_ID=%r(0x%08x)",
		ires,
		ires,
		MY_WINDOW_ID,
		MY_WINDOW_ID,
	)

	if ires == MY_WINDOW_ID:
		logd(
			"\n< кроме себя никого не нашли, остаётся ACT_WINDOW=%r",
			ACT_WINDOW,
		)
		WMCLASS, WMNAME = None, None
		res = None
	else:
		logd(
			"\n< нашли res=%r, WMCLASS=%r, WMNAME=%r",
			res,
			WMCLASS,
			WMNAME,
		)
	return res


def ask_centered(title, message):
	# fixme: 1 нарисовать полноценный диалог с вопросом и кнопками
	# ~ _cmd = (
	# ~ f'zenity --question --title "tkmpvf" --text "{message}" '
	# ~ ' --icon-name "user-trash-full"'
	# ~ )
	_cmd = (
		'yad --question --title="tkmpvf" --use-markup '
		'--image="user-trash-full" '
		f"--text='<span size=\"xx-large\">{message}</span>' --mouse --on-top "
		"--button=\"<span size='xx-large'>Да</span>:0\" "
		"--button=\"<span size='large'>Нет</span>:1\" "
		"--buttons-layout=center "
		# ~ '--width=400 --height=200 '
		'--window-icon="/home/slair/share/icons/_png/'
		'question-exclamation-green-128x128.png" '
	)
	stdout, stderr, ec = do_command(_cmd)
	# ~ stop("ec=%r", ec)
	if ec == 0:
		return True
	return False


def get_volume(fp: str) -> int:
	fpl = fp.lower()
	bnfpl = os.path.basename(fpl)
	dnfpl = os.path.realpath(os.path.dirname(fpl))
	for k, v in D_VOLUMES.items():
		for item in v:
			if item in bnfpl:
				logd("%r in %r -> %r", item, bnfpl, k)
				return k

	logd("dnfpl=%r", dnfpl)
	if dnfpl.endswith("_tg all"):
		logd("return TG_VOLUME")
		return TG_VOLUME
	if dnfpl.endswith("_dev"):
		return DEV_VOLUME
	if dnfpl.endswith("_games"):
		return GAMES_VOLUME
	if dnfpl.endswith("_news"):
		return NEWS_VOLUME
	if dnfpl.endswith("_dev"):
		return DEV_VOLUME
	logd("return TPL_VOLUME")
	return TPL_VOLUME


def prevent_screensaver():
	logd("reseting screensaver")
	subprocess.run(  # nosec
		["/usr/bin/xdg-screensaver", "reset"],
		stdout=subprocess.DEVNULL,
		stderr=subprocess.DEVNULL,
		check=False,
		# close_fds=True по умолчанию, это хорошо
	)


from dataclasses import dataclass


@dataclass
class Sink:
	index: int
	name: str
	rest: str  # всё остальное: модуль, спека, состояние — как есть


def parse_pactl_sinks(output: str) -> list[Sink]:
	sinks = []
	for line in output.splitlines():
		parts = line.split(maxsplit=2)
		if len(parts) < 2:
			continue
		try:
			index = int(parts[0])
		except ValueError:
			continue
		sinks.append(
			Sink(
				index=index,
				name=parts[1],
				rest=parts[2] if len(parts) > 2 else "",
			)
		)
	return sinks


def is_sink_present(sink_name: str) -> bool:
	env = os.environ.copy()
	env["LC_ALL"] = "C"  # добавляем, а не заменяем всё окружение
	try:
		result = subprocess.run(  # nosec
			["pactl", "list", "sinks", "short"],
			capture_output=True,
			text=True,
			check=True,
			env=env,
		)
	except (subprocess.CalledProcessError, FileNotFoundError):
		return False

	logd("result.stdout=%r", result.stdout)
	return any(s.name == sink_name for s in parse_pactl_sinks(result.stdout))


def get_flag(name: str):
	fp_flag_name = opj(FP_FLAG_DIR, name)
	return ope(fp_flag_name)


def set_flag(name: str, state: bool):
	fp_flag_name = opj(FP_FLAG_DIR, name)
	if state:
		if not ope(fp_flag_name):
			with open(fp_flag_name, "w", encoding="utf-8") as f:
				f.write("%d" % os.getpid())
			logd(  # type:ignore[name-defined]
				"created fp_flag_name=%r", fp_flag_name
			)
	else:
		if ope(fp_flag_name):
			os.unlink(fp_flag_name)
			logd(  # type:ignore[name-defined]
				"deleted fp_flag_name=%r", fp_flag_name
			)


class Application(tk.Frame):
	my_state = None
	player_pid = None
	video_folder = video_folder
	_palette = {
		"SystemWindow": "#dac9bf",
		# ~ "SystemWindow" : SystemButtonFace,
	}
	sort_by = None
	videos = []
	first_run = True
	skipped = set()
	lStatus_font = ("Impact", 48)
	lVideoTitle_font = ("Impact", 48)
	need_to_exit = False
	ready = False
	end_title = ""
	tpl_title = "%s"
	tpl_title_paused = "paused - %s"
	paused = False
	hover = True
	normal_pos = None
	need_hide = False

	KP_Enter_pressed = tpc()
	not_announced = True

	def __init__(self, master=None, sort_by="fsize_desc"):
		super().__init__(master)
		# ~ logd("sort_by=%r", sort_by)

		init_restart()

		self.tpc_hide = 0.0

		self.last_prevent_screensaver_tpc = 0.0

		# если сами задумаем выйти после последнего видоса
		self.exit_by_self = False

		self.sort_by = sort_by
		self.master = master
		# todo: надо что-то делать
		# ~ self.master.overrideredirect(True)
		# ~ self._base_title = "tkmpvf - %s" % os.getcwd()
		self._base_title = self.tpl_title
		# ~ self.master.title(self._base_title)
		self.pack(side="top", fill="both", expand=True)

		self.monitors = enum_display_monitors(taskbar=False)
		global MONITOR_INDEX
		MONITOR_INDEX = len(self.monitors) - 1  # type:ignore[name-defined]
		logd("self.monitors=%r", self.monitors)
		self.mon1width = self.monitors[0][2]
		self.mon1height = self.monitors[0][3]
		self.mon2width = self.monitors[1][2]
		self.mon2height = self.monitors[1][3]
		self.p4side = self.mon1width + self.mon2width // 2

		self.display_names = [
			"%sx%s" % (item[2], item[3]) for item in self.monitors
		]

		self.create_widgets()

		self.master.bind("<KeyPress>", self.on_keydown)
		self.master.bind("<KeyRelease>", self.on_keyup)
		self.master.protocol("WM_DELETE_WINDOW", self.do_close_master)  # type:ignore[attr-defined]
		# ~ self.master.bind('<Enter>'
		# ~ , lambda *args: logd("<Enter> args=%r", args))
		# ~ self.master.bind('<Leave>'
		# ~ , lambda *args: logd("<Leave> args=%r", args))

		self.master.bind("<Enter>", self.on_start_hover)
		self.master.bind("<Leave>", self.on_end_hover)

		self.master.bind("<FocusIn>", self.on_focus_in)
		self.master.bind("<FocusOut>", self.on_focus_out)
		self.master.bind("<Motion>", self.on_mouse_move)

		self.master.focus_set()
		self.b_pause.focus_set()

		self.my_state = VIDEO_RENAMED
		self.my_state_start = 1

		if "global" in config and "skipped" in config["global"]:
			skipped_items = config["global"]["skipped"].split(FNSEP)
			# ~ logd("skipped_items= %r", skipped_items)
			# ~ logd("any(skipped_items)= %r", any(skipped_items))
			if any(skipped_items):
				self.prop_skipped = set(skipped_items)
		else:
			self.prop_skipped = set()

		logi("len(self.prop_skipped)=%r", len(self.prop_skipped))

		logd("Starts in %r, self.sort_by=%r", os.getcwd(), self.sort_by)

		htk.hide_window(self.master)
		self.master.geometry("+5000+5000")  # type:ignore[attr-defined]
		self.master.update()
		self.master.withdraw()  # type:ignore[attr-defined]

		geometry = config["global"].get("normal_geometry", None)
		if geometry is not None:
			logd("geometry=%r", geometry)
			# ~ if "-" in geometry:
			# todo: убрать эту константу 1

			# ~ geometry = f"{self.mon2width // 2}x{self.mon2height - TBWT}+{self.p4side}+0"
			self.to_ = htk.geometry2list(geometry)
			self.to_.append(1.1)  # alpha

		self.update_idletasks()
		self.on_every_second()
		self.wid = mod_xdotool.win_active()
		normal_geometry = config["global"].get("normal_geometry", None)
		# ~ normal_geometry = None
		# ~ if normal_geometry is None:
		# todo: убрать эту константу 2
		# ~ normal_geometry = f"{self.mon2width // 2}x{self.mon2height - TBWT}+{self.p4side}+0"
		# ~ change_config("global", "normal_geometry", normal_geometry)
		# ~ save_config()
		self.normal_pos = htk.geometry2tuple(normal_geometry)
		self.hidden_pos = list(self.normal_pos[:])  # type:ignore[index]
		self.hidden_pos[0] += self.normal_pos[2] - 16  # type:ignore[index]
		self.hidden_pos[1] -= self.normal_pos[3] - 16  # type:ignore[index]
		logd(
			"\n< self.normal_pos=%r\n< self.hidden_pos=%r\n< self.wid=0x%0x",
			self.normal_pos,
			self.hidden_pos,
			self.wid,
		)
		htk.anim_window(
			self.master,
			(*htk.geometry2tuple(self.master.geometry()), MIN_ALPHA),  # type:ignore[attr-defined]
			(*self.normal_pos, MAX_ALPHA),  # type:ignore[misc]
		)
		global MY_WINDOW_ID
		MY_WINDOW_ID = get_real_parent_window_id(self.master)
		self.ready = True

	def on_mouse_move(self, e):
		# ~ logd("--- e=%r", e)
		# ~ self.mx, self.my = e.x, e.y
		pass

	def on_hover_change(self, _hover=None):
		if not self.ready:
			return

		current_pos = htk.geometry2tuple(self.master.geometry())  # type:ignore[attr-defined]
		logd("current_pos=%r", current_pos)
		if _hover:
			# fp: окно показываем (скрыты, возврат в нормальную позицию)
			focus_store()
			self.ready = False
			self.hover = True
			self.master.attributes("-topmost", True)  # type:ignore[attr-defined]
			logd(f"\n!showing from {current_pos!r} to {self.normal_pos!r}")
			self.bring_to_front(force=True)
			# ~ self.master.overrideredirect(False)
			htk.anim_window(
				self.master,
				(*current_pos, MIN_ALPHA),
				(*self.normal_pos, MAX_ALPHA),  # type:ignore[misc]
				bounce=False,
			)
			self.ready = True
		else:
			# fp: окно скрываем (открыты)
			time_hidden = tpc() - self.tpc_hide
			if time_hidden < hide_cooldown:
				logd(
					"time_hidden=%r < hide_cooldown=%r",
					time_hidden,
					hide_cooldown,
				)
				return

			self.ready = False
			self.hover = False
			self.master.attributes("-topmost", True)  # type:ignore[attr-defined]
			logd(
				f"\n!hiding from {current_pos} to"
				f" {self.hidden_pos!r} ACT_WINDOW=%r",
				ACT_WINDOW,
			)

			if NO_HIDE_WINDOW:
				# остаёмся на месте
				htk.anim_window(
					self.master,
					(*current_pos, MAX_ALPHA),
					(*current_pos, MIN_ALPHA),
					bounce=False,
				)
				self.master.attributes("-topmost", False)  # type:ignore[attr-defined]
			else:
				htk.anim_window(
					self.master,
					(*current_pos, MAX_ALPHA),
					(*self.hidden_pos, MIN_ALPHA),
					bounce=False,
				)

			self.master.update_idletasks()
			focus_restore(force=True)
			self.tpc_hide = tpc()
			self.ready = True

	def on_focus_in(self, e=None):
		if e.widget == self.master:
			logd("\n> on_focus_in e.widget=%r", e.widget)
		"""self.need_hide = False
		logd("\n>>> НЕ ПРЯЧЕМСЯ! e.widget=%r", e.widget)
		self.update_idletasks()
		logd("--- e.widget=%r", e.widget)
		if not self.ready:
			return

		self.focus_out_tpc = None"""

	def go_hide(self):
		self.update_idletasks()
		# ~ logd("\n> on_focus_out e=%r", e)
		# ~ logd("self.focus_out_tpc=%r", self.focus_out_tpc)

		# ~ if self.need_hide:
		# ~ return

		# ~ if self.focus_out_tpc:
		# ~ logd("self.hover=%r", self.hover)
		# ~ if self.hover and self.need_hide:
		if self.need_hide:
			logd("\n>>>> Поехали ПРЯТАТЬСЯ! self.need_hide=%r", self.need_hide)
			self.hover = False
			self.on_hover_change(self.hover)
			self.need_hide = False
		else:
			logd(
				"\n>>>> НЕ поехали ПРЯТАТЬСЯ! self.hover=%r, self.need_hide=%r",
				self.hover,
				self.need_hide,
			)

	def on_focus_out(self, e=None):
		if e.widget == self.master:
			logd("\n> on_focus_out e.widget=%r", e.widget)
		self.update_idletasks()
		if not self.ready:
			return

		if e.widget == self.master:
			logd("\n>>> ПРЯЧЕМСЯ! e.widget=%r", e.widget)
			self.need_hide = True
			self.focus_out_tpc = tpc()
			self.after(500, self.go_hide)
			# ~ self.update_idletasks()

	def on_start_hover(self, e=None):
		if e.widget == self.master:
			logd("\n>>> on_start_hover e.widget=%r", e.widget)
			if not self.ready:
				return
			self.need_hide = False
			if not self.hover:
				self.hover = True
				self.on_hover_change(self.hover)

	def on_end_hover(self, e=None):
		if not self.ready:
			return

		if e.widget == self.master:
			self.need_hide = True
			logd(
				"\n>>> on_end_hover e.widget=%r self.need_hide=%r",
				e.widget,
				self.need_hide,
			)

			if self.hover and self.need_hide:
				self.hover = False
				# ~ self.on_hover_change(self.hover)
				logd("\n>>> ПРЯЧЕМСЯ! self.need_hide=%r", self.need_hide)
				self.focus_out_tpc = tpc()
				self.after(500, self.go_hide)
			# ~ self.need_hide = False

	def geometry_to_config(self):
		g = self.master.geometry()  # type:ignore[attr-defined]
		# ~ logd("g=%r", g)
		if not g.startswith("1x1+"):
			change_config("global", "geometry", g)

	def ask_for_delete(self):
		seen_files = glob.glob("*.seen")
		if seen_files:
			if DONT_DELETE:
				say_with_queue(
					"Не буду удалять файлы из этого каталога",
					ad=SOUND_DEVICE,
					mpv_volume=SD_VOLUME,
				)
				return

			# ~ if int(self.i_delseen.get()) == 1 or ask_centered(
			if answer := ask_centered(
				# ~ if answer := askyesno(
				"Просмотренные файлы",
				"Удалить просмотренные файлы?",
			):
				logd("answer=%r", answer)
				cwd = os.getcwd()
				logd("cwd=%r", cwd)
				for item in seen_files:
					if not cwd.endswith("tkmpvf"):
						logw("Deleting %r", item)
						os.unlink(item)

	def do_close_master(self, *args, **kwargs):  # noqa
		if not self.ready:
			return

		self.ready = False
		self.need_to_exit = True
		self.stop_player()
		self.geometry_to_config()
		self.ask_for_delete()
		htk.random_disappearance(self.master)
		self.splash.close()
		snd_play_mp_riat("squeezing-toy.wav")
		say_with_queue(
			"Гасим проигрыватель", ad=SOUND_DEVICE, mpv_volume=SD_VOLUME
		)
		os.system("report-videos >/dev/null 2>&1 &")  # nosec
		global EXIT_CODE
		EXIT_CODE = len(self.videos)
		self.master.destroy()

	def refresh(self):
		self.lClock["text"] = datetime.now().strftime("%H:%M:%S")
		self.update()
		self.update_idletasks()

	def start_video(self):
		self.fp_video = None
		while not self.fp_video and self.videos:
			self.fp_video, title, fsize, duration = self.videos.pop(0)
			if self.fp_video in self.prop_skipped:
				self.fp_video = None

		# ~ if "'" in self.fp_video:
		# ~ self.fp_video = self.fp_video.replace("'", "\\'")

		self.sort_videos(self.first_run)
		# ~ logd("self.fp_video=%r", self.fp_video)
		# ~ logd("self.player_pid=%r", self.player_pid)
		self.lVideoTitle["text"] = title
		logd("title=%r", title)
		if OSD_BIN is None:
			loge("Не могу найти OSD_BIN=%r", OSD_BIN)
		else:
			for MI in range(len(self.monitors)):
				_cmd_arr = [
					OSD_BIN,
					"-m",
					str(MI),
					"-p",
					"7",
					"-fi",
					"200",
					"-d",
					"5000",
					"-fo",
					"8000",
					"-f",
					"24",
					"-K",
					"-n",
					"tkmpvf",
					title,
				]
				subprocess.Popen(  # nosec
					_cmd_arr,
					stdout=subprocess.DEVNULL,
					stderr=subprocess.DEVNULL,
					start_new_session=True,
				)

			# ~ time.sleep(0.5)
		self.lVideoTitle["fg"] = COLOR_FG_TITLE
		self.lVideoTitle["bg"] = COLOR_BG_TITLE
		count_videos = len(self.videos)
		if count_videos:
			self.lStatus["text"] = "Осталось %s %s" % (count_videos, "video")
		else:
			self.lStatus["text"] = "Последнее video"
			self.i_exit.set(True)
			self.exit_by_self = True  # сами назначили выход
			self.i_delseen.set(True)

		# fp: ждёт без нарисованных интерфейсов, пока не произнесёт фразы
		wait_for_said(lambda: self.refresh())

		on_start_video(self.fp_video)

		if not PLAYER_BINARY:
			logc("Не могу найти PLAYER_BINARY=%r", PLAYER_BINARY)
			return

		if not self.fp_video:
			logc("Не могу найти self.fp_video=%r", self.fp_video)
			return

		screen = self.display_names.index(self.sv_player_display.get())

		_cmd_arr = [PLAYER_BINARY]
		if self.i_fullscreen.get() == 1:
			_cmd_arr.append("-fs")
		fs_screen = MONITOR_LEFT if IS_FOLDER_TG else screen
		if is_sink_present(PULSE_CS05):
			_cmd_arr.append(f"--audio-device=pulse/{PULSE_CS05}")
		elif is_sink_present(PULSE_TV):
			_cmd_arr.append(f"--audio-device=pulse/{PULSE_TV}")
		else:
			_cmd_arr.append(f"--audio-device=pulse/{PULSE_SPEAKERS}")
		_cmd_arr.append(f"--fs-screen={fs_screen}")
		_cmd_arr.append("--volume-max=500")

		if ADD_BRIGHTNESS:
			_cmd_arr.append("--brightness=16")
		if FASTER_SPEED:
			_cmd_arr.append("--speed=1.33")

		if NIGHT_LOOK:
			if IS_FOLDER_TG:
				_cmd_arr.append(f"--screen={MONITOR_RIGHT}")
		else:
			if IS_FOLDER_TG:
				_cmd_arr.append(f"--screen={MONITOR_LEFT}")

		volume_ = get_volume(self.fp_video)
		_cmd_arr.append(f"--volume={volume_}")

		_cmd_arr.append("--")
		_cmd_arr.append(self.fp_video)
		logd("_cmd_arr=%r", _cmd_arr)
		logd("> _cmd=%r", " ".join(_cmd_arr))

		po = subprocess.Popen(  # nosec
			_cmd_arr,
			stdout=subprocess.DEVNULL,
			stderr=subprocess.DEVNULL,
			stdin=subprocess.DEVNULL,
			start_new_session=True,
		)

		self.player_pid = po.pid  # type:ignore[assignment]

		on_video_started(self.player_pid, self.i_fullscreen.get())
		self.hover = False
		self.need_hide = True
		self.after(500, self.go_hide)

	def bring_to_front(self, force=False):
		if self.i_bring_to_front.get() == 1 or force:
			focus_store()
			self.master.state("normal")  # type:ignore[attr-defined]
			self.b_pause.focus_force()
			self.master.lift()
			self.master.focus_force()
			self.master.attributes("-topmost", True)  # type:ignore[attr-defined]
			self.master.after(
				100,
				lambda: self.master.attributes("-topmost", False),  # type:ignore[attr-defined]
			)
			# ~ self.master.after_idle(self.master.attributes, '-topmost', False)

	def change_label_height(self, label, min_height, max_height):
		label_height = label.winfo_height()  # 326
		label_font = label["font"]  # Impact 48
		label_font_name, label_font_size = label_font.rsplit(maxsplit=1)

		label_font_size = int(label_font_size)

		if label_height > max_height:
			label_font_size -= FS_CHANGE_STEP
			label["font"] = (label_font_name, label_font_size)

		elif label_height < min_height:
			label_font_size += FS_CHANGE_STEP
			label["font"] = (label_font_name, label_font_size)

	def on_every_second(self):
		# ~ self.update()

		set_volume()

		if STOP_SCREENSAVER:
			if (
				tpc() - self.last_prevent_screensaver_tpc
			) > SCREENSAVER_INTERVAL:
				prevent_screensaver()
				self.last_prevent_screensaver_tpc = tpc()

		if not self.ready:
			self.after(REPINT_MSEC, self.on_every_second)
			return

		_start = tpc()
		# ~ logd("self.my_state=%r, duration=%r"
		# ~ , self.my_state, tpc()-self.my_state_start)

		# ~ if hasattr(self, "splash"):
		# ~ logd("self.splash.working=%r", self.splash.working)

		now = datetime.now()
		try:
			self.lClock["text"] = now.strftime("%H:%M:%S")
		except Exception as e:  # noqa
			# ~ if _DEBUG:
			loge("error", exc_info=e)
			self.splash.working = None  # type:ignore[assignment]
			logd("self.splash.working=%r", self.splash.working)
			htk.random_disappearance(self.splash.master)
			self.splash.close()
			self.after(REPINT_MSEC, self.on_every_second)
			return

			# ~ self.master.deiconify()

		# приведём title в порядок
		if not self.paused:
			self._base_title = self.tpl_title % fix2title(
				self.lVideoTitle["text"]
			)
		else:
			self._base_title = self.tpl_title_paused % fix2title(
				self.lVideoTitle["text"]
			)

		title = self._base_title + self.end_title + f" {BASE_TPL_VOLUME}"
		# ~ logd("self._base_title=%r, self.end_title=%r"
		# ~ , self._base_title, self.end_title)
		self.master.title(title)  # type:ignore[attr-defined]

		self.change_label_height(
			self.lVideoTitle, min_height=100, max_height=200
		)

		if self.player_pid and self.my_state == PLAYING:
			self.b_pause["state"] = "normal"
			self.b_skip["state"] = "normal"
			# ~ if not psutil.pid_exists(self.player_pid):
			if not get_pids_by_fn(self.fp_video):
				# fp: PLAY_FINISHED видос закончился
				focus_store()

				self.player_pid = None
				self.b_pause["state"] = "disabled"
				self.b_skip["state"] = "disabled"
				self.my_state = PLAY_FINISHED
				self.my_state_start = tpc()
				self._points_added = 0
				# ~ if not NO_HIDE_WINDOW:

				if self.i_bring_to_front.get():
					self.bring_to_front()
					self.on_hover_change(True)

		if self.my_state == PLAY_FINISHED:
			if (
				tpc() - self.my_state_start > (TIME_TO_RENAME + 1.0)
				and self._points_added >= TIME_TO_RENAME  # type:ignore[has-type]
			):
				if (
					self.fp_video
					and self.fp_video not in self.prop_skipped
					and os.path.exists(self.fp_video)
				):
					rename_status = "<переименовано>"
					color_fg_renamed = COLOR_RENAMED_FG_NORM
					color_bg_renamed = COLOR_RENAMED_BG_NORM

					try:
						os.rename(self.fp_video, self.fp_video + ".seen")
					except PermissionError:
						rename_status = "<не удалось переименовать>\nнет прав"
						color_fg_renamed = COLOR_RENAMED_FG_FAILED
						color_bg_renamed = COLOR_RENAMED_BG_FAILED
					except FileExistsError:
						rename_status = (
							"<не удалось переименовать>\nтакой файл уже есть"
						)
						color_fg_renamed = COLOR_RENAMED_FG_FAILED
						color_bg_renamed = COLOR_RENAMED_BG_FAILED

					# fp: переименовывает vtt файлы
					for st_ext in (".ru.vtt", ".ru.srt"):
						fp_name, ext = os.path.splitext(self.fp_video)
						vtt_fp = fp_name + st_ext
						if os.path.exists(vtt_fp):
							try:
								os.rename(vtt_fp, vtt_fp + ".seen")
							except PermissionError:
								rename_status = (
									"<субтитры не удалось переименовать>\n"
									"нет прав"
								)
								color_fg_renamed = COLOR_RENAMED_FG_FAILED
								color_bg_renamed = COLOR_RENAMED_BG_FAILED
							except FileExistsError:
								rename_status = (
									"<субтитры не удалось "
									"переименовать>\nтакой файл уже есть"
								)
								color_fg_renamed = COLOR_RENAMED_FG_FAILED
								color_bg_renamed = COLOR_RENAMED_BG_FAILED

					self.lVideoTitle["text"] = rename_status
					self.lVideoTitle["fg"] = color_fg_renamed
					self.lVideoTitle["bg"] = color_bg_renamed

				self.my_state = VIDEO_RENAMED
				self.my_state_start = tpc()  # type:ignore[assignment]
				self.after(REPINT_MSEC, self.on_every_second)
				return

			if self._points_added <= TIME_TO_RENAME:  # type:ignore[has-type]
				self.lVideoTitle["text"] += "."
				self._points_added += 1  # type:ignore[has-type]

		elif self.my_state == VIDEO_RENAMED:
			if check_for_restart() and not self.need_to_exit:
				do_restart()

			if tpc() - self.my_state_start > TIME_TO_START:
				# ~ if int(self.i_exit.get()) == 0:
				self.get_videos(self.first_run)
				# ~ logd("len(self.videos)=%r self.first_run=%r"
				# ~ , len(self.videos), self.first_run)

				if self.videos and int(self.i_exit.get()) == 0:
					self.sort_videos(self.first_run)
					if self.first_run:
						self.first_run = None  # type:ignore[assignment]
						logd("self.splash.working=%r", self.splash.working)
						self.splash.working = None  # type:ignore[assignment]
						if not getattr(self.splash, "destroyed", False):
							htk.random_disappearance(self.splash.master)
							self.splash.close()
						self.master.deiconify()  # type:ignore[attr-defined]
						# ~ logd("self.splash.working=%r", self.splash.working)
						# ~ logd("\n! start appearance")
						# fp: show window
						htk.random_appearance_to(
							self.master, self.to_, duration=0.2
						)
						# ~ logd("\n! stop appearance")
					if not self.paused:
						self.start_video()
						self.my_state = PLAYING
						self.my_state_start = tpc()  # type:ignore[assignment]
				else:
					self.my_state = STOPPED
					self.my_state_start = tpc()  # type:ignore[assignment]
					# ~ self.clear_lb_videos()

		elif self.my_state == STOPPED:
			if not self.need_to_exit:
				if not getattr(self, "osd_launched", False):
					# ~ os.system("report-videos >/dev/null 2>&1 &")  # nosec
					self.osd_launched = True

				snd_play_queue(
					SND_CLICK, mpv_volume=SD_VOLUME, ad=SOUND_DEVICE
				)
				state_duration = tpc() - self.my_state_start
				self.lVideoTitle["text"] = "выход через %.1f" % (
					TIME_TO_EXIT - state_duration
				)

				self.lStatus["text"] = "Нет video"
				if state_duration > TIME_TO_EXIT:
					snd_play_queue(
						SND_DRUM, mpv_volume=SD_VOLUME, ad=SOUND_DEVICE
					)
					# ~ self.master.destroy()
					self.do_close_master()

		_duration = tpc() - _start
		if _duration * 1000 > REPINT_MSEC:
			logw("_duration=%r", _duration)

		self.after(REPINT_MSEC, self.on_every_second)

	def send_key_to_player(self, key):
		# ~ logd("ahk=%r, self.player_pid=%r", ahk, self.player_pid)
		if ahk and self.player_pid:
			ahk_pid = "ahk_pid %s" % self.player_pid
			self.win_player = ahk.win_get(title=ahk_pid)
			# ~ logd("ahk_pid=%r, self.win_player=%r", ahk_pid, self.win_player)
			# ~ self.win_player = Window.from_pid(ahk
			# ~ , pid=str(self.player_pid))
			if self.win_player:
				logd("Send %r to %r", key, self.win_player)
				self.win_player.send(key)
				return True
		return False

	def on_keydown(self, e):
		if not self.ready:
			return

		logd("e=%r", e)

	def on_keyup(self, e):
		if not self.ready:
			return

		logd("e=%r", e)

		if e.keysym == "Escape":
			logd("\n! Нажали Escape. Выход.")
			self.do_close_master()
		elif e.keysym == "F5":
			self.i_stop_ss.set(not self.i_stop_ss.get())
			# ~ self.cb_stop_ss_changed()
		elif e.keysym == "F8":
			self.i_bring_to_front.set(not self.i_bring_to_front.get())
		elif e.keysym == "F9":
			self.i_change_focus.set(not self.i_change_focus.get())
		elif e.keysym == "F11":
			self.i_fullscreen.set(not self.i_fullscreen.get())
		elif e.keysym == "F12":
			self.i_exit.set(not self.i_exit.get())
			self.i_delseen.set(not self.i_delseen.get())
			logd("self.i_exit.get()=%r", self.i_exit.get())
		else:
			if e.keysym == "KP_Enter" or e.keysym == "Return":
				passed = tpc() - self.KP_Enter_pressed
				logd("passed=%r", passed)
				if passed < 0.1:
					logw("KP_Enter залип!")
					if self.not_announced:
						say_with_queue(
							"у вас Кнопка залипла. Завершаю работу",
							narrator=random.choice(narrators),  # nosec
							ad=SOUND_DEVICE,
							mpv_volume=SD_VOLUME,
						)
						self.not_announced = False
					self.i_exit.set(True)
					self.i_delseen.set(False)
				self.KP_Enter_pressed = tpc()

			elif e.keysym == "Pause":
				self.paused = not self.paused

			else:
				logd("e=%r", e)

	def say_count_videos(self, count_videos):
		narrator = random.choice(narrators)  # nosec
		if count_videos > 0:
			suffix = random.choice(ann_suffixes)  # nosec
			numsuf = num2text(count_videos, (suffix, "m"))  # .split()
			say_with_queue(
				numsuf,
				narrator=narrator,
				ad=SOUND_DEVICE,
				mpv_volume=SD_VOLUME,
			)
		else:
			say_with_queue(
				"А здесь нет вид^осов",
				narrator=narrator,
				ad=SOUND_DEVICE,
				mpv_volume=SD_VOLUME,
			)
			# ~ say_mp_riat(
			# ~ "А здесь нет вид^осов",
			# ~ narrator=random.choice(narrators),  # nosec
			# ~ )

	def get_videos(self, announce=None):
		folder = self.video_folder
		# ~ logd("os.getcwd()= %r", os.getcwd())
		# ~ self.videos.clear()

		_ = []
		for ext in VIDEO_EXT:
			_ += glob.glob(opj(folder, ext))
			_ += glob.glob(opj(folder, ext.upper()))

		# ~ logd("len(_)=%r", len(_))

		if announce:
			# ~ count_videos = len(_)
			# ~ self.say_count_videos(count_videos)
			# ~ self.bring_to_front()

			# fp: создаём Splash()
			self.splash = Splash(tk.Tk())
			self.splash.l_fn["text"] = ""
			self.splash.l_progress["text"] = ""
			self.update_splash()

		# ~ dp("> checking for deleted videos")
		# ~ logd("self.videos=%r", self.videos)
		for i, video_struct in enumerate(self.videos):
			if video_struct[0] not in _:
				logd("deleting %r %r", i, video_struct)
				del self.videos[i]
		# ~ logd("self.videos=%r", self.videos)

		# ~ dp("> checking for added videos")
		fn_count = 0
		fn_total = len(_)
		_duration = 0
		_fsize = 0
		for fn in _:
			# ~ fn = fix_filename(fn)

			if fn in self.prop_skipped:
				continue

			if not any(e[0] == fn for e in self.videos):
				# ~ dp("! adding", fn)

				if not ope(fn):
					logd("- not exists fn=%r", fn)
					continue

				# считаем без self.prop_skipped, градусник не доходит до 100%
				fn_count += 1

				fsize = os.stat(fn).st_size
				if fsize == 0:
					try:
						os.unlink(fn)
					except PermissionError:
						self.videos.append(
							(
								fn,
								fn + "\nПустой файл! Не могу удалить!",
								fsize,
								(0.0, 0),
							)
						)
				else:
					fn_duration = get_duration(fn)
					new_video = (fn, get_video_title(fn), fsize, fn_duration)
					# ~ logd("adding %r", new_video)
					self.videos.append(new_video)
					if self.exit_by_self:
						# отменяем выход, если назначили его сами
						self.i_exit.set(False)
						self.exit_by_self = False
					# ~ logd("self.i_exit.get()=%r", self.i_exit.get())
					# ~ logd("self.videos=%r", self.videos)

					_duration += fn_duration[0]
					_fsize += fsize

					if announce and self.splash.working:
						# ~ logd("fn=%r", fn)
						if fn[0] == ".":
							self.splash.l_fn["text"] = fn[2:]
						perc = fn_count / fn_total * 100.0
						self.splash.pb["value"] = perc
						# ~ logd("fn_count=%r, fn_total=%r, perc=%r"
						# ~ , fn_count, fn_total, perc)

						self.splash.l_progress["text"] = (
							"%.2f %%" % self.splash.pb["value"]
						)

						self.splash.master.title(  # type:ignore[attr-defined]
							self.splash._title
							+ duration_fmt((_duration,))
							+ "    "
							+ sizeof_fmt(_fsize)
						)

						self.update_splash()

					if not self.splash.working and self.first_run:
						say_with_queue(
							"Гасим проигрыватель",
							ad=SOUND_DEVICE,
							mpv_volume=SD_VOLUME,
						)
						snd_play_mp_riat("squeezing-toy.wav")
						self.master.destroy()
						EXIT(16)

		save_cache(DUR_CACHE_FP, dur_cache)

		logd(
			"announce=%r, self.splash.working=%r",
			announce,
			self.splash.working,
		)
		if announce and self.splash.working:
			logd("closing %r", self.splash)
			self.splash.close()

			logd("\n> fn_count=%r", fn_count)

			self.say_count_videos(fn_count)

		# ~ if fn_count == 0:
		# ~ # todo: сказать здесь файлов нет
		# ~ logd("Exiting fn_count=%r", fn_count)
		# ~ else:
		# ~ # todo: сказать здесь столько-то файлов нет

	def clear_lb_videos(self):
		self.lbVideosDurations.delete(0, tk.END)
		self.lbVideosSizes.delete(0, tk.END)
		self.lbVideosTitles.delete(0, tk.END)

	def sort_videos(self, announce=None):
		self.clear_lb_videos()

		if not self.videos:
			dp("! empty self.videos")
			return

		self.bVideoDuration["text"] = sDURATION
		self.bVideoSize["text"] = sFSIZE
		self.bVideoTitle["text"] = sTITLE
		self.bVideoFilename["text"] = sFN

		if self.sort_by == "duration_desc":
			self.videos.sort(key=lambda x: x[3][0], reverse=True)
			self.bVideoDuration["text"] = sDURATION_DESC

		elif self.sort_by == "duration_asc":
			self.videos.sort(key=lambda x: x[3][0], reverse=False)
			self.bVideoDuration["text"] = sDURATION_ASC

		elif self.sort_by == "fsize_desc":
			self.videos.sort(key=lambda x: x[2], reverse=True)
			self.bVideoSize["text"] = sFSIZE_DESC

		elif self.sort_by == "fsize_asc":
			self.videos.sort(key=lambda x: x[2], reverse=False)
			self.bVideoSize["text"] = sFSIZE_ASC

		elif self.sort_by == "fn_desc":
			self.videos.sort(key=lambda x: x[0].lower(), reverse=True)
			self.bVideoFilename["text"] = sFN_DESC

		elif self.sort_by == "fn_asc":
			self.videos.sort(key=lambda x: x[0].lower(), reverse=False)
			self.bVideoFilename["text"] = sFN_ASC

		elif self.sort_by == "title_desc":
			self.videos.sort(key=lambda x: x[1], reverse=True)
			self.bVideoTitle["text"] = sTITLE_DESC

		elif self.sort_by == "title_asc":
			self.videos.sort(key=lambda x: x[1], reverse=False)
			self.bVideoTitle["text"] = sTITLE_ASC

		else:
			loge("\n! unknown self.sort_by=%r" % self.sort_by)

		idx = 0
		max_len_fsize = 0
		max_len_duration = 0
		total_duration = 0
		total_fsize = 0
		for item in self.videos:
			fn, title, fsize, duration = item
			total_duration += duration[0]
			total_fsize += fsize
			sduration = duration_fmt(duration)
			sfsize = sizeof_fmt(fsize)
			self.lbVideosDurations.insert(tk.END, sduration)
			self.lbVideosSizes.insert(tk.END, sfsize)
			self.lbVideosTitles.insert(
				tk.END, " " + title.replace("\n", " / ")
			)

			bgcolor = self._palette["SystemWindow"]
			if idx % 2 == 0:  # odd
				bgcolor = darker(bgcolor)
			else:  # even
				bgcolor = bgcolor

			self.lbVideosSizes.itemconfig(idx, bg=bgcolor)
			self.lbVideosDurations.itemconfig(idx, bg=bgcolor)
			self.lbVideosTitles.itemconfig(idx, bg=bgcolor)

			idx += 1

			if max_len_fsize < len(sfsize):
				max_len_fsize = len(sfsize)
			if max_len_duration < len(sduration):
				max_len_duration = len(sduration)

			self.update_splash()

		self.lbVideosDurations["width"] = max_len_duration
		self.lbVideosSizes["width"] = max_len_fsize + 1

		del_status = ""
		if not DONT_DELETE:
			del_status = " (удаляем файлы)"

		self.end_title = (
			" - Всего: "
			+ duration_fmt((total_duration, None))
			+ "    "
			+ sizeof_fmt(total_fsize)
			+ f" - {MY_NAME}{del_status}"
		)
		# ~ + (" *" if config.my_changed else "")

		if announce:
			narrator = random.choice(narrators)  # nosec
			total_duration_str = td2words(timedelta(seconds=total_duration))
			self.update_splash()
			say_with_queue(
				total_duration_str,
				narrator=narrator,
				ad=SOUND_DEVICE,
				mpv_volume=SD_VOLUME,
			)

	def update_splash(self):
		if self.splash.working:
			try:
				self.splash.update()
			except tk.TclError as e:  # noqa: F841
				logd("tk.TclError", exc_info=e)
				# ~ logd("Не успели :(")
				pass

	def set_sort(self, _sort_by):
		if self.sort_by == _sort_by + "_desc":
			self.sort_by = _sort_by + "_asc"
		elif self.sort_by == _sort_by + "_asc":
			self.sort_by = _sort_by + "_desc"
		else:
			self.sort_by = _sort_by + "_desc"
		self.sort_videos()

	def set_sort_duration(self):
		self.set_sort("duration")

	def set_sort_fsize(self):
		self.set_sort("fsize")

	def set_sort_fn(self):
		self.set_sort("fn")

	def set_sort_title(self):
		self.set_sort("title")

	def pause_video(self):
		self.paused = not self.paused
		# todo: send pause to player
		if ahk and self.player_pid:
			self.win_player = Window.from_pid(  # pylint: disable=E0601
				ahk,
				pid=str(self.player_pid),
			)
			if self.win_player:
				self.win_player.send("p")

	def skip_video(self):
		# done: Переспросить перед добавлением видоса в пропущенные
		if messagebox.askyesno(
			_("Skipped"), _("Do you want add current video into skipped?")
		):
			_set = self.prop_skipped
			_set.add(self.fp_video)
			self.prop_skipped = _set
			# ~ self.stop_player()
			self.restart_player()

	def clear_skipped(self):
		# done: Переспросить перед очисткой пропущенных видосов
		if messagebox.askyesno(
			_("Skipped"), _("Do you want to clear skipped?")
		):
			self.prop_skipped = set()
			self.restart_player()

	def create_widgets(self):
		self.uf = tk.Frame(self, relief="groove", bd=2)
		self.uf.pack(side="top", fill="x", expand=False, pady=8, padx=4)
		# ~ mim = tk.PhotoImage(file = "/home/slair/share/cote-640x360.png")
		self.lClock = tk.Label(
			self.uf, text="<lClock>", font=("a_LCDNova", 56)
		)
		self.lClock.pack(side="right", anchor="n", pady=4)

		self.lStatus = tk.Label(
			self.uf, text="<<Статус>>", font=("Impact", 48), fg="#804000"
		)

		self.lStatus.bind(
			"<Configure>",
			lambda e: self.lStatus.config(
				wraplength=self.lStatus.winfo_width()
			),
		)

		self.lStatus.pack(
			side="left", fill="both", expand=True, padx=4, pady=8
		)

		self.mf = tk.Frame(self)
		self.mf.pack(side="top", fill="x", expand=False)

		self.f_video = tk.Frame(self.mf)  # фрейм для кнопок к текущему видео
		self.f_video.pack(side="top", fill="x", expand=False, pady=0, padx=4)

		self.b_pause = tk.Button(
			self.f_video,
			text=" Пауза ",
			command=self.pause_video,
			highlightthickness=0,
			font=DEFAULT_FONT,
		)
		self.b_pause.pack(side="left", fill="y", expand=False, pady=4, padx=4)

		self.b_skip = tk.Button(
			self.f_video,
			text=" Пропустить ",
			command=self.skip_video,
			highlightthickness=0,
			font=DEFAULT_FONT,
		)
		self.b_skip.pack(side="left", fill="y", expand=False, pady=4, padx=4)

		# ~ self.i_stop_ss = tk.IntVar(
		# ~ value=int(config["global"].get("stop_screensaver", "1"))
		# ~ )

		self.i_stop_ss = tk.IntVar(value=0)

		self.cb_stop_ss = tk.Checkbutton(
			self.f_video,
			text=_("Stop ScreenSaver (F5)"),
			variable=self.i_stop_ss,
			onvalue=1,
			offvalue=0,
			bd=1,
			relief="raised",
			highlightthickness=0,
			# ~ command=self.cb_stop_ss_changed,
			font=DEFAULT_FONT,
			activebackground=C_GREEN,
			activeforeground=C_YELLOW,
			indicatoron=0,
			selectcolor=C_GREEN,
		)
		self.cb_stop_ss.pack(
			side="left", fill="y", padx=4, pady=4, ipady=4, ipadx=4
		)
		self.i_stop_ss.trace_add("write", self.cb_stop_ss_changed)
		self.i_stop_ss.set(0)

		self.i_fullscreen = tk.IntVar(
			value=int(config["global"].get("fullscreen", "0"))
		)

		self.cb_fullscreen = tk.Checkbutton(
			self.f_video,
			text=_("Fullscreen (F11)"),
			variable=self.i_fullscreen,
			onvalue=1,
			offvalue=0,
			bd=1,
			relief="raised",
			highlightthickness=0,
			command=self.cb_fullscreen_changed,
			font=DEFAULT_FONT,
		)
		self.cb_fullscreen.pack(
			side="left", fill="y", padx=4, pady=4, ipady=4, ipadx=4
		)

		self.sv_player_display = tk.StringVar(
			value=self.display_names[
				int(config["global"].get("fs-screen", "0"))
			]
		)

		# done: Выбор монитора для фулскрина
		self.cb_display = ttk.Combobox(
			self.f_video,
			state="readonly",
			textvariable=self.sv_player_display,
			values=self.display_names,
			font=DEFAULT_FONT,
		)
		self.cb_display.pack(side="left", fill="y", pady=4, padx=4)
		self.cb_display.bind("<<ComboboxSelected>>", self.display_selected)

		self.i_bring_to_front = tk.IntVar(
			value=int(config["global"].get("bring_to_front", "1"))
		)
		self.i_bring_to_front.trace_add(
			"write", self.on_i_change_bring_to_front
		)

		self.cb_bring_to_front = tk.Checkbutton(
			self.f_video,
			text=_("Всплывать после видоса (F8)"),
			highlightthickness=0,
			variable=self.i_bring_to_front,
			onvalue=1,
			offvalue=0,
			bd=1,
			relief="raised",
			command=self.cb_bring_to_front_changed,
			font=DEFAULT_FONT,
		)
		self.cb_bring_to_front.pack(
			side="left", fill="y", pady=4, padx=4, ipady=4, ipadx=4
		)

		self.i_change_focus = tk.IntVar(
			value=int(config["global"].get("change_focus", "1"))
		)
		self.i_change_focus.trace_add("write", self.on_i_change_focus_change)

		"""
		if IS_FOLDER_TG:
			self.i_change_focus.set("1")
			global CHANGE_FOCUS
			CHANGE_FOCUS = bool(self.i_change_focus.get())
			self.i_bring_to_front.set("0")
		else:
			self.i_change_focus.set("0")
			self.i_bring_to_front.set("1")
		"""
		# fp: менять фокус и показывать окно для всех
		self.i_change_focus.set("1")
		global CHANGE_FOCUS
		CHANGE_FOCUS = bool(self.i_change_focus.get())
		self.i_bring_to_front.set("0")

		self.cb_change_focus = tk.Checkbutton(
			self.f_video,
			text=_("Менять фокус (F9)"),
			highlightthickness=0,
			variable=self.i_change_focus,
			onvalue=1,
			offvalue=0,
			bd=1,
			relief="raised",
			# ~ command=self.cb_change_focus_changed,
			font=DEFAULT_FONT,
		)
		self.cb_change_focus.pack(
			side="left", fill="y", pady=4, padx=4, ipady=4, ipadx=4
		)

		self.i_exit = tk.IntVar(
			value=int(config["global"].get("exit_after_play", "0"))
		)

		self.cb_exit = tk.Checkbutton(
			self.f_video,
			text=_("Exit (F12)"),
			highlightthickness=0,
			variable=self.i_exit,
			onvalue=1,
			offvalue=0,
			bd=1,
			relief="raised",
			# ~ command=self.cb_exit_changed,
			font=DEFAULT_FONT,
			activebackground=C_RED,
			activeforeground=C_YELLOW,
			indicatoron=0,
			selectcolor=C_RED,
		)
		self.cb_exit.pack(
			side="left", fill="y", pady=4, padx=4, ipady=4, ipadx=4
		)
		self.i_exit.trace_add("write", self.cb_exit_changed)

		self.i_delseen = tk.IntVar(
			value=int(config["global"].get("delete_seen_files", "0"))
		)

		self.cb_delseen = tk.Checkbutton(
			self.f_video,
			text=_("Delete seen"),
			highlightthickness=0,
			variable=self.i_delseen,
			onvalue=1,
			offvalue=0,
			bd=1,
			relief="raised",
			# ~ command=self.cb_delseen_changed,
			font=DEFAULT_FONT,
			activebackground=C_ORANGE,
			activeforeground=C_BLACK,
			indicatoron=0,
			selectcolor=C_ORANGE,
		)
		self.cb_delseen.pack(
			side="left", fill="y", pady=4, padx=4, ipady=4, ipadx=4
		)
		self.i_delseen.trace_add("write", self.cb_delseen_changed)

		self.tpl_clear_skipped = " Очистить %d пропущенных "
		self.b_clear_skipped = tk.Button(
			self.f_video,
			text=self.tpl_clear_skipped % len(self.prop_skipped),
			highlightthickness=0,
			command=self.clear_skipped,
			font=DEFAULT_FONT,
		)
		self.b_clear_skipped.pack(
			side="right", fill="y", expand=False, pady=4, padx=4
		)

		self.lVideoTitle = tk.Label(
			self.mf,
			text="",
			relief="groove",
			bd=2,
			font=("Impact", 48),
			wraplength=0,
			fg="#000080",
		)

		self.lVideoTitle.bind(
			"<Configure>",
			lambda e: self.lVideoTitle.config(
				wraplength=self.lVideoTitle.winfo_width()
			),
		)

		self.lVideoTitle.pack(
			side="top", fill="x", expand=True, ipadx=8, ipady=8, pady=4, padx=4
		)

		self.lf = tk.Frame(self, bg=get_random_color())
		self.lf.pack(side="top", fill="both", expand=True)

		# ~ self.tFont = ("Liberation Sans Narrow", 24)
		self.tFont = ("Ubuntu Condensed", 24)

		self.df = tk.Frame(self.lf, bg=get_random_color())
		self.df.pack(side="left", fill="y", expand=False)

		self.bVideoDuration = tk.Button(
			self.df,
			text=sDURATION,
			highlightthickness=0,
			command=self.set_sort_duration,
		)
		self.bVideoDuration.pack(side="top", fill="x", expand=False)

		self.lbVideosDurations = tk.Listbox(
			self.df,
			activestyle="none",
			highlightthickness=0,
			justify="center",
			font=self.tFont,
			bd=0,
			bg=self._palette["SystemWindow"],
		)
		self.lbVideosDurations.pack(
			side="top", fill="both", expand=True, pady=0
		)

		self.sf = tk.Frame(self.lf, bg=get_random_color())
		self.sf.pack(side="left", fill="both", expand=False)

		self.bVideoSize = tk.Button(
			self.sf,
			text=sFSIZE,
			highlightthickness=0,
			command=self.set_sort_fsize,
		)
		self.bVideoSize.pack(side="top", fill="x", expand=False)

		self.lbVideosSizes = tk.Listbox(
			self.sf,
			activestyle="none",
			justify="center",
			font=self.tFont,
			bd=0,
			highlightthickness=1,
			highlightbackground="darkgray",
			bg=self._palette["SystemWindow"],
		)
		self.lbVideosSizes.pack(side="top", fill="y", expand=True, pady=0)

		self.tf = tk.Frame(self.lf, bg=get_random_color())
		self.tf.pack(side="left", fill="both", expand=True)

		self.fTitleButtons = tk.Frame(self.tf, bg=get_random_color())
		self.fTitleButtons.pack(side="top", fill="x", expand=False)

		self.bVideoTitle = tk.Button(
			self.fTitleButtons,
			text=sTITLE,
			highlightthickness=0,
			command=self.set_sort_title,
		)
		self.bVideoTitle.pack(side="left", fill="x", expand=True)

		self.bVideoFilename = tk.Button(
			self.fTitleButtons,
			text=sFN,
			highlightthickness=0,
			command=self.set_sort_fn,
		)
		self.bVideoFilename.pack(side="left", fill="x", expand=False)

		self.lbVideosTitles = tk.Listbox(
			self.tf,
			activestyle="none",
			justify="left",
			font=self.tFont,
			bd=0,
			highlightthickness=0,
			bg=self._palette["SystemWindow"],
		)
		self.lbVideosTitles.pack(side="top", fill="both", expand=True, pady=0)

		# ~ for w in all_children(self):
		# ~ w.bind("<KeyPress>", self.on_keypress)
		# ~ w.bind("<KeyRelease>", self.on_keyup)

	def on_i_change_focus_change(self, var, index, mode):
		self.need_hide = False
		logd("var=%r, index=%r, mode=%r", var, index, mode)
		global CHANGE_FOCUS
		CHANGE_FOCUS = bool(self.i_change_focus.get())
		change_config("global", "change_focus", str(self.i_change_focus.get()))
		logd("\n>>>>> смена фокуса изменена CHANGE_FOCUS=%r", CHANGE_FOCUS)

	def on_i_change_bring_to_front(self, var, index, mode):
		self.need_hide = False
		logd("var=%r, index=%r, mode=%r", var, index, mode)
		# ~ global CHANGE_FOCUS
		# ~ CHANGE_FOCUS = bool(self.i_change_focus.get())
		change_config(
			"global", "bring_to_front", str(self.i_bring_to_front.get())
		)
		# ~ logd("\n>>>>> смена фокуса изменена CHANGE_FOCUS=%r", CHANGE_FOCUS)

	def stop_player(self):
		self.my_state = STOPPED
		self.my_state_start = tpc()  # type:ignore[assignment]
		if WIN32:
			self.send_key_to_player(chr(27))
		elif LINUX:
			os.system(
				"wmctrl -v -x -c vdpau.mpv || "
				"wmctrl -v -x -c gl.mpv || "
				"wmctrl -v -x  -c xv.mpv || "
				"wmctrl -v -x  -c mpv || "
				"killall mpv || "
				"killall -9 mpv"
			)  # nosec
		start_exit = tpc()
		# ~ while self.player_pid and psutil.pid_exists(self.player_pid):
		while self.player_pid and get_pids_by_fn(self.fp_video):
			exit_duration = tpc() - start_exit
			logd(
				"Waiting %r for the %r (%r) to die",
				exit_duration,
				self.player_pid,
				PLAYER_BINARY,
			)
			time.sleep(0.1)
			if exit_duration > MAX_TIME_TO_DIE:
				logd("Killing %r (%r)", self.player_pid, PLAYER_BINARY)
				os.kill(self.player_pid)
				start_exit = tpc()

	def restart_player(self):
		self.stop_player()
		self.my_state = VIDEO_RENAMED
		self.my_state_start = tpc()  # type:ignore[assignment]

	def cb_fullscreen_changed(self):
		self.need_hide = False
		value = self.i_fullscreen.get()
		config_changed = change_config("global", "fullscreen", str(value))
		if config_changed:
			# ~ self.restart_player()
			if value:
				self.send_key_to_player("F")
			else:
				self.send_key_to_player("G")

	def cb_stop_ss_changed(self, *args):
		logd("args=%r", args)
		self.need_hide = False
		value = self.i_stop_ss.get()
		if value == 1:
			# todo: рисуем включенную кнопку self.cb_stop_ss
			self.cb_stop_ss.config(
				bg=C_GREEN, fg=C_YELLOW, font=DEFAULT_FONT_BOLD
			)
		else:
			# todo: рисуем выключенную кнопку self.cb_stop_ss
			self.cb_stop_ss.config(bg=BG_NONE, fg=FG_NONE, font=DEFAULT_FONT)
		config_changed = change_config(
			"global", "stop_screensaver", str(value)
		)
		if config_changed:
			global STOP_SCREENSAVER
			STOP_SCREENSAVER = True if value == 1 else False
			logd("value=%r, STOP_SCREENSAVER=%r", value, STOP_SCREENSAVER)

	def cb_bring_to_front_changed(self):
		self.need_hide = False
		change_config(
			"global", "bring_to_front", str(self.i_bring_to_front.get())
		)

	def cb_exit_changed(self, *args):
		logd("args=%r", args)
		value = self.i_exit.get()
		if value == 1:
			# todo: рисуем включенную кнопку self.cb_exit
			self.cb_exit.config(bg=C_RED1, fg=C_YELLOW, font=DEFAULT_FONT_BOLD)
			logd('self.cb_exit.config(bg="#e06565")')
			set_flag("tkmpvf-exit", True)
		else:
			# todo: рисуем выключенную кнопку self.cb_exit
			# ~ self.cb_exit.config(bg=None)
			self.cb_exit.config(bg=BG_NONE, fg=FG_NONE, font=DEFAULT_FONT)
			logd("self.cb_exit.config(bg=None)")
			set_flag("tkmpvf-exit", False)
		# ~ change_config("global", "exit_after_play"
		# ~ , str(self.i_exit.get()))
		self.need_hide = False

	def cb_delseen_changed(self, *args):
		# ~ change_config("global", "delete_seen_files"
		# ~ , str(self.i_delseen.get()))
		logd("args=%r", args)
		value = self.i_delseen.get()
		if value == 1:
			# todo: рисуем включенную кнопку self.cb_delseen
			self.cb_delseen.config(
				bg=C_ORANGE, fg=C_BLACK, font=DEFAULT_FONT_BOLD
			)
		else:
			# todo: рисуем выключенную кнопку self.cb_delseen
			self.cb_delseen.config(bg=BG_NONE, fg=FG_NONE, font=DEFAULT_FONT)

	def display_selected(self, event):  # noqa
		selection = self.cb_display.get()
		config_changed = change_config(
			"global", "fs-screen", self.display_names.index(selection)
		)
		if config_changed:
			self.restart_player()

	@property
	def prop_skipped(self):
		return self.skipped

	@prop_skipped.setter
	def prop_skipped(self, val):
		self.skipped = val
		# ~ logd("self.skipped= %r", self.skipped)

		change_config("global", "skipped", FNSEP.join(sorted(self.skipped)))

		self.b_clear_skipped["text"] = self.tpl_clear_skipped % len(
			self.skipped
		)

		if self.skipped:
			self.b_clear_skipped["state"] = "normal"
		else:
			self.b_clear_skipped["state"] = "disabled"


def get_real_parent_window_id(widget):
	child_id = widget.winfo_id()
	# Получаем hex с префиксом 0x как любят иксы
	child_hex = f"0x{child_id:x}"

	cmd = ["xwininfo", "-id", child_hex, "-tree"]
	result = subprocess.run(cmd, capture_output=True, text=True)  # nosec

	# Ищем строку "Parent window id: 0x..."
	match = re.search(r"Parent window id: (0x[0-9a-f]+)", result.stdout)
	if match:
		parent_hex = match.group(1)
		return int(parent_hex, 16)
	return None


def main():
	# done: Загрузка настроек
	load_config()

	root = tk.Tk(className="tkmpvf")
	# ~ root.wm_class("tkmpvf", "MainWindow")
	# ~ MY_WINDOW_ID = root.winfo_id()
	# ~ root.overrideredirect(1)

	# ~ sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
	# ~ logd("screen=%rx%r", sw, sh)

	geometry = config["global"].get("geometry", None)
	if geometry:
		root.geometry(geometry)
	else:
		root.geometry(
			"1024x512+" + str(1366 - 1024 - 7) + "+" + str(720 - 512 - 31)
		)

	SCRIPTPATH = os.path.dirname(os.path.realpath(__file__))
	icon = tk.PhotoImage(file=os.path.join(SCRIPTPATH, "icon.png"))
	root.iconphoto(True, icon)

	# ~ logd("sys.argv=%r", sys.argv)
	if len(sys.argv) > 1 and sys.argv[1][0] == "-":
		app = Application(root, sys.argv[1][1:])
	else:
		app = Application(root)
	# ~ MY_WINDOW_ID = app.winfo_id()
	app.mainloop()


if __name__ == "__main__":
	if isRunningFromSciTE():
		ST = True
	else:
		ST = False

	if already_running(TS_PORT):
		loge("ALREADY_RUNNING TS_PORT=%r", TS_PORT)
		EXIT(121, "cache")

	create_pid_file()

	if ope(DUR_CACHE_FP):
		try:
			dur_cache = load_cache(DUR_CACHE_FP)
		except Exception as e:
			logd("dur_cache = load_cache(%r)", DUR_CACHE_FP, exc_info=e)

	if len(sys.argv) > 1:
		folder = sys.argv[1]
		if folder[0] != "-":
			if os.path.isdir(folder):
				os.chdir(folder)
			else:
				logw("Это не каталог - %r", folder)

	logi("Starting %r in %r", " ".join(sys.argv), os.getcwd())

	if DONT_DELETE:
		say_with_queue(
			"Не буду удалять файлы из этого каталога",
			mpv_volume=SD_VOLUME,
			ad=SOUND_DEVICE,
		)
	else:
		say_with_queue(
			"Просмотренные файлы будут удалены из этого каталога",
			mpv_volume=SD_VOLUME,
			ad=SOUND_DEVICE,
		)

	main()
	saymod.TS_ACTIVE = False
	del_pid_file()
	EXIT()
