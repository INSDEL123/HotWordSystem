import requests
import re
import datetime
import os
from bs4 import BeautifulSoup

def get_bilibili_cid(bvid):
    """通过BV号获取视频的CID (Chat ID)"""
    url = f"https://api.bilibili.com/x/player/pagelist?bvid={bvid}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    try:
        resp = requests.get(url, headers=headers).json()
        if resp['code'] == 0:
            # 默认获取第一个分P
            return resp['data'][0]['cid']
    except Exception as e:
        print(f"Error getting CID: {e}")
    return None

def fetch_bilibili_danmaku(bvid, output_file):
    """爬取弹幕并保存为系统特定格式 [HH:MM:SS] Content"""
    cid = get_bilibili_cid(bvid)
    if not cid:
        return False, "无法获取视频CID，请检查BV号是否正确"

    xml_url = f"https://api.bilibili.com/x/v1/dm/list.so?oid={cid}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    try:
        resp = requests.get(xml_url, headers=headers)
        resp.encoding = 'utf-8'
        soup = BeautifulSoup(resp.text, 'xml')
        
        entries = []
        d_tags = soup.find_all('d')
        
        for d in d_tags:
            # B站xml格式: p="时间戳(秒),..."
            p_attr = d['p'].split(',')
            seconds = float(p_attr[0])
            content = d.text.strip()
            
            # 转换时间格式
            td = datetime.timedelta(seconds=int(seconds))
            # 格式化为 HH:MM:SS，注意 datetime直接转可能有天数，这里简单处理
            total_seconds = int(seconds)
            h = total_seconds // 3600
            m = (total_seconds % 3600) // 60
            s = total_seconds % 60
            time_str = f"[{h:02d}:{m:02d}:{s:02d}]"
            
            # 简单的清洗，去掉过短的
            if len(content) > 0:
                entries.append((total_seconds, f"{time_str} {content}"))
        
        # 按时间排序
        entries.sort(key=lambda x: x[0])
        
        # 写入文件
        with open(output_file, 'w', encoding='utf-8') as f:
            for _, line in entries:
                f.write(line + "\n")
                
        return True, f"成功爬取 {len(entries)} 条弹幕！"
        
    except Exception as e:
        return False, f"爬取失败: {e}"
