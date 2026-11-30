from ._common import UA_OLD, MASTER_M3U8, PACKED_JS, hls


def callistanise(url, file_name, logger, progress):
    headers = {'User-Agent': UA_OLD, 'Referer': url, 'Origin': url}
    return hls(url, file_name, logger, progress, headers, [PACKED_JS, MASTER_M3U8],
               list_match=True, deobfuscate=True)
