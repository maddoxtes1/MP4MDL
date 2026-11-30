from ._common import UA_OLD, hls


def oneupload(url, file_name, logger, progress):
    headers = {'User-Agent': UA_OLD, "Referer": "https://oneupload.net/", "Origin": "https://oneupload.net"}
    stream_headers = {'Referer': headers['Referer'], 'Origin': headers['Origin']}
    return hls(url, file_name, logger, progress, headers, r'file:"(https?://[^"]+\.m3u8[^"]*)"',
               stream_headers=stream_headers)
