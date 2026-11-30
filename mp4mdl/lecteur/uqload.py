from ._common import UA_131, MASTER_M3U8, PACKED_JS, hls


def uqload(url, file_name, logger, progress):
    headers = {"User-Agent": UA_131}
    return hls(url, file_name, logger, progress, headers, [PACKED_JS, MASTER_M3U8],
               list_match=True, deobfuscate=True)
