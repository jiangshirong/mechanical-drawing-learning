extends Node

signal status_changed
const URL := "https://jixiezhitu-rongyiguanghai-zoue.oss-cn-guangzhou.aliyuncs.com/updates/windows/"
const LIMIT := 256 * 1024 * 1024
var base := ""
var key := CryptoKey.new()
var current := 0
var busy := false
var pending := false
var status := ""
var folder := ""
var request := HTTPRequest.new()

func _init() -> void:
	if not FileAccess.file_exists("res://release.json"):
		return
	var cfg = JSON.parse_string(FileAccess.get_file_as_string("res://release.json"))
	if not cfg is Dictionary or not cfg.get("public") is String or not cfg.get("base") is String:
		return
	if cfg.base.length() != 64 or not cfg.base.is_valid_hex_number() or key.load_from_string(cfg.public, true) != OK:
		return
	base = cfg.base
	folder = OS.get_user_data_dir().path_join("updates/" + base + "/")
	if not DirAccess.dir_exists_absolute(folder):
		return
	var versions: Array[int] = []
	for name in DirAccess.get_files_at(folder):
		if name.ends_with(".json") and name.get_basename().is_valid_int():
			versions.append(int(name.get_basename()))
	versions.sort()
	versions.reverse()
	for version in versions:
		if version <= 0:
			continue
		var path := folder + str(version)
		var info := verify_manifest(FileAccess.get_file_as_string(path + ".json"))
		if info.get("version") != version or not valid_file(path + ".zip", info):
			continue
		if ProjectSettings.load_resource_pack(path + ".zip", true):
			current = version
			break

func _ready() -> void:
	add_child(request)
	request.max_redirects = 0
	request.accept_gzip = false

func verify_manifest(raw: String) -> Dictionary:
	var doc = JSON.parse_string(raw)
	if not doc is Dictionary or not doc.get("message") is String or not doc.get("signature") is String:
		return {}
	var fields: PackedStringArray = doc.message.split(":")
	if fields.size() != 4 or fields[0] != base or base.is_empty():
		return {}
	if not fields[1].is_valid_int() or not fields[2].is_valid_int() or fields[3].length()!=64 or not fields[3].is_valid_hex_number():
		return {}
	var version := int(fields[1])
	var size := int(fields[2])
	# Version zero is the signed full release with no downloadable patch.
	if version == 0:
		if fields[1] != "0" or fields[2] != "0" or fields[3] != "".sha256_text():
			return {}
	elif version < 0 or version > 2147483647 or size <= 0 or size > LIMIT:
		return {}
	if not Crypto.new().verify(HashingContext.HASH_SHA256, doc.message.sha256_buffer(), Marshalls.base64_to_raw(doc.signature), key):
		return {}
	return {"version":version, "size":size, "sha":fields[3]}

func valid_file(path: String, info: Dictionary) -> bool:
	var file := FileAccess.open(path, FileAccess.READ)
	if not file or file.get_length() != info.size:
		return false
	file.close()
	return FileAccess.get_sha256(path) == info.sha

func finish(message: String) -> void:
	status = message
	busy = false
	status_changed.emit()

func check() -> void:
	if busy or pending:
		return
	if base.is_empty():
		finish("开发版未配置发行基线")
		return
	busy = true
	status = "正在检查更新…"
	status_changed.emit()
	request.timeout = 15
	request.body_size_limit = 8192
	request.download_file = ""
	var url := URL + base + "/"
	if request.request(url + "latest.json") != OK:
		finish("无法连接更新服务")
		return
	var result: Array = await request.request_completed
	if result[1] == 403:
		finish("更新清单未开放读取（403）")
		return
	if result[1] == 404:
		finish("尚未发布更新")
		return
	if result[0] != HTTPRequest.RESULT_SUCCESS or result[1] != 200:
		finish("检查失败，请稍后重试")
		return
	var raw: String = result[3].get_string_from_utf8()
	var info := verify_manifest(raw)
	if info.is_empty():
		finish("更新清单校验失败")
		return
	if info.version <= current:
		finish("已是最新版本")
		return
	if DirAccess.make_dir_recursive_absolute(folder) != OK:
		finish("无法创建更新目录")
		return
	status = "正在下载增量包（%s）…" % String.humanize_size(info.size)
	status_changed.emit()
	var path := folder + str(info.version)
	var temp := path + "." + str(OS.get_process_id()) + ".tmp"
	request.timeout = 180
	request.body_size_limit = info.size
	request.download_file = temp
	if request.request(url + info.sha + ".zip") != OK:
		finish("无法启动下载")
		return
	result = await request.request_completed
	if result[0] != HTTPRequest.RESULT_SUCCESS or result[1] != 200 or not valid_file(temp, info):
		if FileAccess.file_exists(temp):
			DirAccess.remove_absolute(temp)
		finish("下载或校验失败，请重试")
		return
	if DirAccess.rename_absolute(temp, path + ".zip") != OK:
		finish("无法保存更新包")
		return
	var file := FileAccess.open(temp, FileAccess.WRITE)
	if not file or not file.store_string(raw):
		finish("无法保存更新清单")
		return
	file.close()
	if DirAccess.rename_absolute(temp, path + ".json") != OK:
		finish("无法保存更新清单")
		return
	pending = true
	finish("更新已就绪，重新打开软件后生效")
