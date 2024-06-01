import os
import random

gif_ids = [
    "CgACAgQAAxkBAAKPvmZbjrsFMxmk5t0lHj3669UILC53AAIQBQACiMcNUiFJDVoaJbp8NQQ",
    "CgACAgQAAxkBAAKPv2Zbjsoq5q5pAQWsHS3RcvtpxkIpAAIuAwACKC8FUwhIUPrGt5XgNQQ",
    "CgACAgQAAxkBAAKPwGZbjswwEn97meiJfHt738YoA4NOAALUAgACexIkU6z4c-Bwww1iNQQ",
    "CgACAgQAAxkBAAKPwWZbjs1XRDhLLXGRv4cvtwamAAF5RgAC-QIAAmuCFFME1X6DVEL7_TUE",
    "CgACAgQAAxkBAAKPwmZbjs5XZSg-sIDHZxefyoy4vxDfAALDBAACOgksU-AkXBB2aEnDNQQ",
    "CgACAgQAAxkBAAKPw2Zbjs_DuniW1W8RGj-uTU_laJTJAALYAgACfvYVUx_W-kVvk8FgNQQ",
    "CgACAgQAAxkBAAKPxGZbjs8vzLf_lLwe5jKngLkZmmYiAAIXBgACrOuVUnddE3JSwPm5NQQ",
    "CgACAgQAAxkBAAKPxWZbjtCXtz3BynSq_U8Idnv4zgMDAAJoAwACvvPdUQl3_HzPktECNQQ",
    "CgACAgQAAxkBAAKPxmZbjtFqs79Vfa9jMBHgzRO-BVuGAAKWAwAC9V8sUMpu6FM5o2gmNQQ"
]


def get_random_gif():
    import random
    gif_file_id = random.choice(gif_ids)
    return gif_file_id