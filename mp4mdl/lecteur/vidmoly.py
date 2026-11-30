from ._common import UA_OLD, MASTER_M3U8, hls


def vidmoly(url, file_name, logger, progress):
    headers = {'User-Agent': UA_OLD, "Referer": "https://vidmoly.to/", "Origin": "https://vidmoly.to"}
    stream_headers = {'Referer': headers['Referer'], 'Origin': headers['Origin']}
    return hls(url, file_name, logger, progress, headers, MASTER_M3U8, stream_headers=stream_headers,
               list_match=True)
