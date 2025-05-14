# Description 

This project is a library that allows you to download MP4 files with video links.

# Requirement

- FFMPEG

# Install

- pip install mp4mdl

# Usages 

url = "https://video.sibnet.ru/shell.php?videoid=0000000"

downloader = mp4mdl(
    download_path=r"/temporary/path",
    final_path=rf"/final/path/file.mp4", 
    url=url
    )

status = downloader.download()

print(f"download status for file.mp4: {status})


# Website Supported

- video.sibnet.ru
- vidmoly.to
- oneupload.to
- sendvid.com
