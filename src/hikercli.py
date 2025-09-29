#!/usr/bin/env python3
# src/hikercli.py - Pro Async HikerCLI: Full Implementation, Safe Cache, DRY Helper - Forged by SHADOWHacker-GOD, Sep 29, 2025
import asyncio
import json
import sys
import urllib.request  # For legacy downloads
import codecs
from typing import List, Dict, Any, Optional, Callable
from pathlib import Path
from datetime import datetime
from geopy.geocoders import Nominatim
from prettytable import PrettyTable
from hikerapi import Client as HikerClient
from hikerapi import __version__ as hk
from tenacity import retry, stop_after_attempt, wait_random_exponential
import structlog
import redis.asyncio as aredis
from src import printcolors as pc
from src import config as config

logger = structlog.get_logger()

class CommandOutput:
    def __init__(self, data: Dict[str, Any]):
        self.data = data
        self.timestamp = datetime.now().isoformat()

class HikerCLI:
    def __init__(self, target: str, is_file: bool, is_json: bool, is_cli: bool, output_dir: str, clear_cookies: bool):
        self.output_dir = output_dir or "output"
        self.target = target
        self.is_file = is_file
        self.is_json = is_json
        self.is_cli = is_cli
        self.config = config.Config()
        self.redis = aredis.from_url(self.config.settings.redis_url)
        self.geolocator = Nominatim(user_agent="shadowgram_hiker_pro")
        self.target_id = None
        self.is_private = True
        self.following = False
        self.writeFile = is_file
        self.jsonDump = is_json
        self.cli_mode = is_cli
        token = self.config.settings.get_hiker_token()
        if not token:
            raise ValueError("HikerAPI token required - set HIkerAPI_TOKEN in .env")
        self.hiker = HikerClient(token=token)
        logger.info("HikerAPI shadow activated")
        if clear_cookies:
            asyncio.create_task(self.clear_cache())

    @retry(stop=stop_after_attempt(3), wait=wait_random_exponential(min=2, max=10))
    async def set_target(self, target: str):
        await self.rate_limit()
        cache_key = f"hiker:target:{target}"
        cached = await self.redis.get(cache_key)
        if cached:
            user = json.loads(cached)
        else:
            try:
                user = await asyncio.to_thread(self.hiker.user_by_username_v3, target)
                await self.redis.set(cache_key, json.dumps(user), ex=1800)
            except Exception as e:
                logger.error(f"Target set rift: {e}")
                raise
        self.target = target
        self.target_id = user['pk']
        self.is_private = user['is_private']
        self.__print_target_banner__()
        self.output_dir = Path(self.output_dir) / str(self.target)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def rate_limit(self):
        delay = random.uniform(2, 5)
        await asyncio.sleep(delay)
        logger.debug(f"Hiker delay: {delay:.2f}s")

    def __print_target_banner__(self):
        pc.printout("Target: ", pc.GREEN)
        pc.printout(str(self.target), pc.CYAN)
        pc.printout(" [" + str(self.target_id) + "]")
        if self.is_private:
            pc.printout(" [PRIVATE PROFILE]", pc.BLUE)
        print("\n")

    async def change_target(self):
        target_input = await asyncio.get_event_loop().run_in_executor(None, input, "Insert new target username: ")
        await self.set_target(target_input)

    async def __get_feed__(self, limit: int = -1) -> List[Dict]:
        cache_key = f"hiker:feed:{self.target}:{limit}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        data = []
        next_page_id = ""
        while True:
            await self.rate_limit()
            result = await asyncio.to_thread(self.hiker.user_medias_v3, self.target_id, page_id=next_page_id)
            batch = result.get("response", {}).get("items", [])
            data.extend(batch)
            next_page_id = result.get("next_page_id")
            if limit > -1 and len(data) >= limit:
                break
            if not next_page_id:
                break
        await self.redis.set(cache_key, json.dumps(data), ex=3600)
        return data

    async def __get_comments__(self, media_id: str, limit: int = -1) -> List[Dict]:
        cache_key = f"hiker:comments:{media_id}:{limit}"
        cached = await self.redis.get(cache_key)
        if cached:
            return json.loads(cached)
        data = []
        next_page_id = ""
        while True:
            await self.rate_limit()
            try:
                result = await asyncio.to_thread(self.hiker.media_comments_v3, media_id, page_id=next_page_id)
                batch = result.get("response", {}).get("comments", [])
                data.extend(batch)
                next_page_id = result.get("next_page_id")
                if limit > -1 and len(data) >= limit:
                    break
                if not next_page_id:
                    break
            except Exception as e:
                msg = str(e)
                pc.printout(msg, pc.RED)
                if "Entries not found" in msg:
                    break
                raise
        await self.redis.set(cache_key, json.dumps(data), ex=1800)
        return data

    async def get_addrs(self):
        if self.check_private_profile():
            return
        await self.rate_limit()
        data = await self.__get_feed__()
        locations = {}
        for post in data:
            if "location" in post and post["location"] is not None:
                if "lat" in post["location"] and "lng" in post["location"]:
                    lat = post["location"]["lat"]
                    lng = post["location"]["lng"]
                    locations[str(lat) + ', ' + str(lng)] = post.get("taken_at")
        addresses = {}
        for k, v in locations.items():
            details = self.geolocator.reverse(k)
            unix_timestamp = datetime.fromtimestamp(v)
            addresses[details.address] = unix_timestamp.strftime('%Y-%m-%d %H:%M:%S')
        sort_addresses = sorted(addresses.items(), key=lambda p: p[1], reverse=True)
        if len(sort_addresses) > 0:
            t = PrettyTable()
            t.field_names = ['Post', 'Address', 'Time']
            t.align["Post"] = "l"
            t.align["Address"] = "l"
            t.align["Time"] = "l"
            pc.printout("\nWoohoo! We found " + str(len(sort_addresses)) + " addresses\n", pc.GREEN)
            i = 1
            json_data = {}
            addrs_list = []
            for address, time in sort_addresses:
                t.add_row([str(i), address, time])
                if self.jsonDump:
                    addr = {"address": address, "time": time}
                    addrs_list.append(addr)
                i = i + 1
            if self.writeFile:
                file_name = str(self.output_dir) + "/" + self.target + "_addrs.txt"
                with open(file_name, "w") as f:
                    f.write(str(t))
            if self.jsonDump:
                json_data['address'] = addrs_list
                json_file_name = str(self.output_dir) + "/" + self.target + "_addrs.json"
                with open(json_file_name, 'w') as f:
                    json.dump(json_data, f)
            print(t)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_captions(self):
        if self.check_private_profile():
            return
        await self.rate_limit()
        data = await self.__get_feed__()
        captions = []
        counter = 0
        try:
            for item in data:
                if "caption" in item:
                    if item["caption"] is not None:
                        text = item["caption"]["text"]
                        captions.append(text)
                        counter = counter + 1
                        sys.stdout.write("\rFound %i" % counter)
                        sys.stdout.flush()
        except AttributeError:
            pass
        except KeyError:
            pass
        if counter > 0:
            pc.printout("\nWoohoo! We found " + str(counter) + " captions\n", pc.GREEN)
            file = None
            if self.writeFile:
                file_name = str(self.output_dir) + "/" + self.target + "_captions.txt"
                file = open(file_name, "w")
            for s in captions:
                print(s + "\n")
                if self.writeFile:
                    file.write(s + "\n")
            if self.jsonDump:
                json_data = {"captions": captions}
                json_file_name = str(self.output_dir) + "/" + self.target + "_captions.json"
                with open(json_file_name, "w") as f:
                    json.dump(json_data, f)
            if file is not None:
                file.close()
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_total_comments(self):
        if self.check_private_profile():
            return
        await self.rate_limit()
        data = await self.__get_feed__()
        comments_counter = 0
        posts = 0
        for post in data:
            comments_counter += post['comment_count']
            posts += 1
        if self.writeFile:
            file_name = str(self.output_dir)