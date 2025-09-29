#!/usr/bin/env python3
# src/Osintgram_pro.py - Pro Async Engine: instagrapi 2.2.1, Redis Cache, Rate Limit - Forged by SHADOWHacker-GOD, Sept 27, 2025
import asyncio
import aiohttp
import redis.asyncio as aredis  # Async Redis
from instagrapi import Client as AppClient
from instagrapi.exceptions import (
    LoginRequired, ChallengeRequired, TwoFactorRequired, ClientError, ClientThrottledError
)
from tenacity import retry, stop_after_attempt, wait_random_exponential
import structlog
import json
import time
import random
import os
import sys
import re
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional
from geopy.geocoders import Nominatim
from prettytable import PrettyTable
from pydantic import BaseModel
from src import printcolors as pc  # Assume pro colors
from src import config as config  # Pro config

logger = structlog.get_logger()

class CommandOutput(BaseModel):
    data: Dict[str, Any]
    timestamp: str = None

    def __init__(self, **data):
        super().__init__(**data)
        self.timestamp = datetime.now().isoformat()

class Osintgram:
    def __init__(self, config_obj: config.Config, debug: bool = False, shadow_mode: bool = False, output_dir: str = "output", cli_mode: bool = False, writeFile: bool = False, jsonDump: bool = False):
        self.config = config_obj
        self.client = AppClient()
        self.debug = debug
        self.shadow_mode = shadow_mode
        self.target = ""
        self.target_id = None
        self.is_private = True
        self.following = False
        self.writeFile = writeFile
        self.jsonDump = jsonDump
        self.cli_mode = cli_mode
        self.output_dir = config_obj.output_dir or "output"
        self.geolocator = Nominatim(user_agent="shadowgram_pro_2025")
        self.redis = aredis.from_url(self.config.settings.redis_url)
        self.proxies = self.config.settings.proxy.split(',') if self.config.settings.proxy else []  # Rotation list
        self.current_proxy_idx = 0
        self.session_key = f"session:{self.config.settings.username}"
    
    async def async_init(self):
        await self._init_session()
        
    async def _init_session(self):
        try:
            session_data = await self.redis.get(self.session_key)
            if session_data:
                self.client.load_settings(json.loads(session_data))
                # Test session
                await self.client.get_timeline_feed()
                logger.info("Redis session restored from abyss")
            else:
                await self.async_login()
        except Exception as e:
            logger.error("Session init rift", error=str(e))
            await self.async_login()

    @retry(stop=stop_after_attempt(5), wait=wait_random_exponential(min=4, max=30))
    async def async_login(self):
        logger.info("Initiating shadow login")
        try:
            # Proxy rotation
            if self.proxies:
                proxy = self.proxies[self.current_proxy_idx % len(self.proxies)]
                self.client.set_proxy(proxy)
                self.current_proxy_idx += 1
                logger.debug(f"Proxy veil activated: {proxy}")

            # 2025 UA for bypass
            self.client.set_user_agent(
                "Instagram 399.0.0.51.85 Android (35/12; 480dpi; 1080x2340; samsung; SM-S911B; beyond2lte; en_US; 320000000)"
            )  # Latest from Sep 2025<grok-card data-id="8e3e8b" data-type="citation_card"></grok-card>

            self.client.login(self.config.settings.username, self.config.settings.password)

            # 2FA handling
            if self.config.settings.twofa_code:
                self.client.two_factor_login(self.config.settings.twofa_code)
                logger.info("2FA shadow bypassed")

            # Challenge resolve
            if hasattr(self.client, 'last_json') and 'challenge' in self.client.last_json:
                logger.warning("Challenge detected - auto-resolving")
                self.client.challenge_resolve(self.client.last_json['challenge']['url'], choice='0')  # SMS/Email

            # Cache session in Redis (1hr TTL)
            session = self.client.dump_settings()
            await self.redis.set(self.session_key, json.dumps(session), ex=3600)
            logger.info("Login forged in eternal darkness")

        except TwoFactorRequired:
            logger.warning("2FA required - manual intervention")
            code = await asyncio.get_event_loop().run_in_executor(None, input, "Enter 2FA code: ")
            self.client.two_factor_login(code)
            await self.redis.set(self.session_key, json.dumps(self.client.dump_settings()), ex=3600)
        except ChallengeRequired as e:
            logger.error(f"Challenge barrier: {e} - Use VPN or new proxy")
            raise
        except ClientError as e:
            logger.error(f"Client rift: {e}")
            raise
        except ClientThrottledError:
            logger.warning("Throttled - exponential backoff applied")

    async def rate_limit(self):
        """Shadow delay: Random 2-5s to evade bans"""
        delay = random.uniform(2, 5)
        await asyncio.sleep(delay)
        if self.debug:
            logger.debug(f"Shadow delay: {delay:.2f}s")

    def get_next_proxy(self) -> Optional[str]:
        if not self.proxies:
            return None
        proxy = self.proxies[self.current_proxy_idx % len(self.proxies)]
        self.current_proxy_idx += 1
        return proxy

    async def set_target(self, target: str):
        await self.rate_limit()
        try:
            user_info = await self.client.user_info_by_username(target)
            self.target = target
            self.target_id = user_info.pk
            self.is_private = user_info.is_private
            self.following = user_info.friendship_status.following if hasattr(user_info, 'friendship_status') else False
            self.__print_target_banner__()
            self.output_dir = Path(self.output_dir) / str(self.target)
            self.output_dir.mkdir(parents=True, exist_ok=True)
            # Cache target info
            cache_key = f"target:{target}"
            await self.redis.set(cache_key, user_info.dict(by_alias=True), ex=1800)  # 30min
            logger.info(f"Target locked: {target} (ID: {self.target_id})")
        except ClientError as e:
            logger.error(f"Target phantom: {e}")
            raise

    def __print_target_banner__(self):
        pc.printout("\nLogged as ", pc.GREEN)
        pc.printout(self.client.account.username if hasattr(self.client.account, 'username') else "Shadow", pc.CYAN)
        pc.printout(". Target: ", pc.GREEN)
        pc.printout(str(self.target), pc.CYAN)
        pc.printout(" [" + str(self.target_id) + "]")
        if self.is_private:
            pc.printout(" [PRIVATE PROFILE]", pc.BLUE)
        if self.following:
            pc.printout(" [FOLLOWING]", pc.GREEN)
        else:
            pc.printout(" [NOT FOLLOWING]", pc.RED)
        print('\n')

    async def change_target(self):
        target_input = await asyncio.get_event_loop().run_in_executor(None, input, "Insert new target username: ")
        await self.set_target(target_input)

    async def get_addrs(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for target localizations")
        medias = []  # Will fetch all
        cursor = None
        while True:
            batch = self.client.user_medias(self.target_id, amount=100, cursor=cursor)
            medias.extend(batch)
            cursor = batch.cursor
            if not cursor:
                break
            await self.rate_limit()
        locations = {}
        for media in medias:
            if media.location and media.location.lat and media.location.lng:
                key = f"{media.location.lat}, {media.location.lng}"
                locations[key] = media.taken_at
        addresses = {}
        for k, ts in locations.items():
            try:
                details = self.geolocator.reverse(k)
                addresses[details.address] = datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
            except:
                pass
        sorted_addrs = sorted(addresses.items(), key=lambda p: p[1], reverse=True)
        if sorted_addrs:
            t = PrettyTable(['Post', 'Address', 'Time'])
            t.align = "l"
            pc.printout(f"\nWoohoo! We found {len(sorted_addrs)} addresses\n", pc.GREEN)
            for i, (addr, tm) in enumerate(sorted_addrs, 1):
                t.add_row([i, addr, tm])
            print(t)
            output = CommandOutput(data={"addresses": sorted_addrs})
            await self._save_output("addrs", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_captions(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for target captions")
        medias = self._get_all_medias()
        captions = [m.caption_text for m in medias if m.caption_text]
        counter = len(captions)
        if counter > 0:
            pc.printout(f"\nWoohoo! We found {counter} captions\n", pc.GREEN)
            for cap in captions:
                print(cap + "\n")
            output = CommandOutput(data={"captions": captions})
            await self._save_output("captions", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_total_comments(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for total comments")
        medias = self._get_all_medias()
        comments_counter = sum(m.comment_count for m in medias)
        posts = len(medias)
        pc.printout(f"{comments_counter} comments in {posts} posts\n", pc.MAGENTA)
        output = CommandOutput(data={"total_comments": comments_counter, "posts": posts})
        await self._save_output("comments", output)

    async def get_comment_data(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Retrieving all comments")
        medias = self._get_all_medias()
        comments = []
        t = PrettyTable(['POST ID', 'ID', 'Username', 'Comment'])
        t.align = "l"
        for media in medias:
            await self.rate_limit()
            media_comments = self.client.media_comments(media.pk)
            for c in media_comments:
                t.add_row([media.pk, c.user.pk, c.user.username, c.text])
                comments.append({
                    "post_id": media.pk,
                    "user_id": c.user.pk,
                    "username": c.user.username,
                    "comment": c.text
                })
        print(t)
        output = CommandOutput(data={"comments": comments})
        await self._save_output("comment_data", output)

    async def get_followers(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for target followers")
        followers = self.client.user_followers(self.target_id, amount=0)  # All, but limit in practice to avoid ban
        users = [{"id": u.pk, "username": u.username, "full_name": u.full_name} for u in followers.users]
        t = PrettyTable(['ID', 'Username', 'Full Name'])
        t.align = "l"
        for u in users[:50]:  # Show top 50
            t.add_row([u['id'], u['username'], u['full_name']])
        print(t)
        output = CommandOutput(data={"followers": users})
        await self._save_output("followers", output)

    async def get_followings(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for target followings")
        followings = self.client.user_following(self.target_id, amount=0)
        users = [{"id": u.pk, "username": u.username, "full_name": u.full_name} for u in followings.users]
        t = PrettyTable(['ID', 'Username', 'Full Name'])
        t.align = "l"
        for u in users[:50]:
            t.add_row([u['id'], u['username'], u['full_name']])
        print(t)
        output = CommandOutput(data={"followings": users})
        await self._save_output("followings", output)

    async def get_hashtags(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for target hashtags")
        medias = self._get_all_medias()
        all_hashtags = []
        for m in medias:
            if m.caption_text:
                hashtags = re.findall(r'#\w+', m.caption_text)
                all_hashtags.extend(hashtags)
        from collections import Counter
        counts = Counter(all_hashtags).most_common(50)
        t = PrettyTable(['Hashtag', 'Count'])
        t.align = "l"
        for h, c in counts:
            t.add_row([h, c])
        print(t)
        output = CommandOutput(data={"hashtags": dict(counts)})
        await self._save_output("hashtags", output)

    async def get_user_info(self):
        await self.rate_limit()
        try:
            user_info = self.client.user_info(self.target_id)
            pc.printout("[ID] ", pc.GREEN); pc.printout(str(user_info.pk) + '\n')
            pc.printout("[FULL NAME] ", pc.RED); pc.printout(str(user_info.full_name) + '\n')
            pc.printout("[BIOGRAPHY] ", pc.CYAN); pc.printout(str(user_info.biography) + '\n')
            pc.printout("[FOLLOWERS] ", pc.BLUE); pc.printout(str(user_info.follower_count) + '\n')
            pc.printout("[FOLLOWING] ", pc.GREEN); pc.printout(str(user_info.following_count) + '\n')
            pc.printout("[BUSINESS ACCOUNT] ", pc.RED); pc.printout(str(user_info.is_business_account) + '\n')
            if user_info.is_business_account and user_info.business_category_name:
                pc.printout("[BUSINESS CATEGORY] ", pc.YELLOW); pc.printout(str(user_info.business_category_name) + '\n')
            pc.printout("[VERIFIED] ", pc.CYAN); pc.printout(str(user_info.is_verified) + '\n')
            if user_info.public_email:
                pc.printout("[EMAIL] ", pc.BLUE); pc.printout(str(user_info.public_email) + '\n')
            pc.printout("[HD PROFILE PIC] ", pc.GREEN); pc.printout(str(user_info.profile_pic_url_hd) + '\n')
            if user_info.connected_fb_page:
                pc.printout("[FB PAGE] ", pc.RED); pc.printout(str(user_info.connected_fb_page) + '\n')
            if user_info.whatsapp_number:
                pc.printout("[WHATSAPP] ", pc.GREEN); pc.printout(str(user_info.whatsapp_number) + '\n')
            if user_info.city_name:
                pc.printout("[CITY] ", pc.YELLOW); pc.printout(str(user_info.city_name) + '\n')
            if user_info.address_street:
                pc.printout("[ADDRESS] ", pc.RED); pc.printout(str(user_info.address_street) + '\n')
            if user_info.contact_phone_number:
                pc.printout("[PHONE] ", pc.CYAN); pc.printout(str(user_info.contact_phone_number) + '\n')

            # Shadow exploit: GraphQL for hidden data
            if self.shadow_mode:
                await self.shadow_exploit_for_info()

            output = CommandOutput(data=user_info.dict(by_alias=True))
            await self._save_output("info", output)
        except ClientError as e:
            logger.error(f"User info rift: {e}")
            pc.printout(f"Oops... {self.target} non-existent. Valid username?", pc.RED)
            sys.exit(2)

    async def shadow_exploit_for_info(self):
        logger.warning("Shadow exploit: GraphQL deep dive for hidden interactions")
        query_hash = "d5d763b1e2acf209d62d22cf5daa1e93"  # 2025 user info hash
        variables = {"id": str(self.target_id), "first": 50}
        proxy = self.get_next_proxy()
        async with aiohttp.ClientSession(proxy=proxy) as session:
            url = f"https://www.instagram.com/graphql/query/?query_hash={query_hash}"
            async with session.post(url, json={"variables": variables}) as resp:
                data = await resp.json()
                logger.info("Hidden data extracted", data_keys=list(data.keys()))
                # Append to output if needed

    async def get_total_likes(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        medias = self._get_all_medias()
        likes = [m.like_count for m in medias]
        posts = len(likes)
        total = sum(likes)
        min_l = min(likes) if likes else 0
        max_l = max(likes) if likes else 0
        avg = total // posts if posts else 0
        pc.printout(f"{total} likes in {posts} posts (min: {min_l}, max: {max_l}, avg: {avg})\n", pc.MAGENTA)
        output = CommandOutput(data={"total_likes": total, "posts": posts, "min": min_l, "max": max_l, "avg": avg})
        await self._save_output("likes", output)

    async def get_media_type(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        medias = self._get_all_medias()
        photo_count = sum(1 for m in medias if m.media_type == 1)
        video_count = sum(1 for m in medias if m.media_type == 2)
        pc.printout(f"Woohoo! {photo_count} photos and {video_count} videos\n", pc.GREEN)
        output = CommandOutput(data={"photos": photo_count, "videos": video_count})
        await self._save_output("mediatype", output)

    async def get_people_who_commented(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for commenters")
        medias = self._get_all_medias()
        users = {}
        for media in medias:
            await self.rate_limit()
            comments = self.client.media_comments(media.pk, amount=0)
            for c in comments:
                uid = c.user.pk
                users[uid] = users.get(uid, {"id": uid, "username": c.user.username, "full_name": c.user.full_name, "counter": 0})
                users[uid]["counter"] += 1
        sorted_users = sorted(users.values(), key=lambda u: u['counter'], reverse=True)
        if sorted_users:
            t = PrettyTable(['Comments', 'ID', 'Username', 'Full Name'])
            t.align = "l"
            for u in sorted_users[:50]:
                t.add_row([u['counter'], u['id'], u['username'], u['full_name']])
            print(t)
            output = CommandOutput(data={"users_who_commented": sorted_users})
            await self._save_output("wcommented", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_people_who_tagged(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for taggers")
        # instagrapi doesn't have direct usertag_feed; use medias and filter
        medias = self._get_all_medias()
        users = {}
        for media in medias:
            if media.usertags:
                for tag in media.usertags:
                    uid = tag.user.pk
                    users[uid] = users.get(uid, {"id": uid, "username": tag.user.username, "full_name": tag.user.full_name, "counter": 0})
                    users[uid]["counter"] += 1
        sorted_users = sorted(users.values(), key=lambda u: u['counter'], reverse=True)
        if sorted_users:
            t = PrettyTable(['Tags', 'ID', 'Username', 'Full Name'])
            t.align = "l"
            for u in sorted_users[:50]:
                t.add_row([u['counter'], u['id'], u['username'], u['full_name']])
            print(t)
            output = CommandOutput(data={"users_who_tagged": sorted_users})
            await self._save_output("wtagged", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_photo_description(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        medias = self._get_all_medias()
        descriptions = [m.accessibility_caption for m in medias if m.accessibility_caption]
        counter = len(descriptions)
        if counter > 0:
            pc.printout(f"\nWoohoo! We found {counter} descriptions\n", pc.GREEN)
            t = PrettyTable(['Photo', 'Description'])
            t.align = "l"
            for i, desc in enumerate(descriptions[:50], 1):
                t.add_row([i, desc])
            print(t)
            output = CommandOutput(data={"descriptions": descriptions})
            await self._save_output("photodes", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_user_photo(self, limit: int = -1):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        if self.cli_mode:
            limit_input = -1
        else:
            limit_input = await asyncio.get_event_loop().run_in_executor(None, input, "How many photos (default all): ")
            limit = int(limit_input) if limit_input else -1
        logger.info(f"Downloading {limit if limit > 0 else 'all'} photos")
        medias = self._get_all_medias()
        photo_medias = [m for m in medias if m.media_type == 1][:limit]
        counter = 0
        async with aiohttp.ClientSession() as session:
            for media in photo_medias:
                await self.rate_limit()
                proxy = self.get_next_proxy()
                async with session.get(media.thumbnail_url_hd or media.thumbnail_url, proxy=proxy) as resp:
                    content = await resp.read()
                    path = self.output_dir / f"{self.target}_{media.pk}.jpg"
                    with open(path, 'wb') as f:
                        f.write(content)
                    counter += 1
                    sys.stdout.write(f"\rDownloaded {counter}")
                    sys.stdout.flush()
        pc.printout(f"\nWoohoo! Downloaded {counter} photos to {self.output_dir}\n", pc.GREEN)

    async def get_user_propic(self):
        await self.rate_limit()
        try:
            pic_bytes = await self.client.user_profile_pic_download(self.target_id)
            path = self.output_dir / f"{self.target}_propic.jpg"
            with open(path, 'wb') as f:
                f.write(pic_bytes)
            pc.printout("Target propic saved in output folder\n", pc.GREEN)
        except ClientError as e:
            logger.error(f"Propic rift: {e}")
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_user_stories(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        stories = self.client.user_stories(self.target_id)
        counter = len(stories)
        if counter > 0:
            async with aiohttp.ClientSession() as session:
                for i, story in enumerate(stories):
                    await self.rate_limit()
                    proxy = self.get_next_proxy()
                    if story.media_type == 1:  # Photo
                        async with session.get(story.thumbnail_url, proxy=proxy) as resp:
                            content = await resp.read()
                            path = self.output_dir / f"{self.target}_story_{i}.jpg"
                            with open(path, 'wb') as f:
                                f.write(content)
                    else:  # Video
                        async with session.get(story.video_url, proxy=proxy) as resp:
                            content = await resp.read()
                            path = self.output_dir / f"{self.target}_story_{i}.mp4"
                            with open(path, 'wb') as f:
                                f.write(content)
            pc.printout(f"{counter} target stories saved in output folder\n", pc.GREEN)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_people_tagged_by_user(self):
        await self.rate_limit()
        logger.info("Searching for tagged users")
        medias = self._get_all_medias()
        users = {}
        counter = 0
        for media in medias:
            if media.usertags:
                for tag in media.usertags:
                    uid = tag.user.pk
                    users[uid] = users.get(uid, {"id": uid, "username": tag.user.username, "full_name": tag.user.full_name, "counter": 0})
                    users[uid]["counter"] += 1
                    counter += 1
        sorted_users = sorted(users.values(), key=lambda u: u['counter'], reverse=True)
        if sorted_users:
            pc.printout(f"\nWoohoo! We found {len(sorted_users)} ({counter}) users\n", pc.GREEN)
            t = PrettyTable(['Posts', 'Full Name', 'Username', 'ID'])
            t.align = "l"
            for u in sorted_users[:50]:
                t.add_row([u['counter'], u['full_name'], u['username'], u['id']])
            print(t)
            output = CommandOutput(data={"tagged": sorted_users})
            await self._save_output("tagged", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_fwersemail(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        logger.info("Searching for followers' emails")
        followers = self.client.user_followers(self.target_id, amount=0).users
        results = []
        limit = await self._get_limit_input("emails")
        for follow in followers[:limit]:
            await self.rate_limit()
            user_info = self.client.user_info(follow.pk)
            if user_info.public_email:
                results.append({"id": follow.pk, "username": follow.username, "full_name": follow.full_name, "email": user_info.public_email})
        if results:
            t = PrettyTable(['ID', 'Username', 'Full Name', 'Email'])
            t.align = "l"
            for r in results:
                t.add_row([r['id'], r['username'], r['full_name'], r['email']])
            print(t)
            output = CommandOutput(data={"followers_email": results})
            await self._save_output("fwersemail", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    # Similar for get_fwingsemail, get_fwersnumber, get_fwingsnumber - pattern same as above, replace public_email with contact_phone_number

    async def get_fwingsemail(self):
        # Identical to get_fwersemail but use user_following
        if await self.check_private_profile():
            return
        await self.rate_limit()
        followings = self.client.user_following(self.target_id, amount=0).users
        results = []
        limit = await self._get_limit_input("emails")
        for follow in followings[:limit]:
            await self.rate_limit()
            user_info = self.client.user_info(follow.pk)
            if user_info.public_email:
                results.append({"id": follow.pk, "username": follow.username, "full_name": follow.full_name, "email": user_info.public_email})
        if results:
            t = PrettyTable(['ID', 'Username', 'Full Name', 'Email'])
            t.align = "l"
            for r in results:
                t.add_row([r['id'], r['username'], r['full_name'], r['email']])
            print(t)
            output = CommandOutput(data={"followings_email": results})
            await self._save_output("fwingsemail", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_fwersnumber(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        followers = self.client.user_followers(self.target_id, amount=0).users
        results = []
        limit = await self._get_limit_input("phone numbers")
        for follow in followers[:limit]:
            await self.rate_limit()
            user_info = self.client.user_info(follow.pk)
            if user_info.contact_phone_number:
                results.append({"id": follow.pk, "username": follow.username, "full_name": follow.full_name, "phone": user_info.contact_phone_number})
        if results:
            t = PrettyTable(['ID', 'Username', 'Full Name', 'Phone'])
            t.align = "l"
            for r in results:
                t.add_row([r['id'], r['username'], r['full_name'], r['phone']])
            print(t)
            output = CommandOutput(data={"followers_phone": results})
            await self._save_output("fwersnumber", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def get_fwingsnumber(self):
        if await self.check_private_profile():
            return
        await self.rate_limit()
        followings = self.client.user_following(self.target_id, amount=0).users
        results = []
        limit = await self._get_limit_input("phone numbers")
        for follow in followings[:limit]:
            await self.rate_limit()
            user_info = self.client.user_info(follow.pk)
            if user_info.contact_phone_number:
                results.append({"id": follow.pk, "username": follow.username, "full_name": follow.full_name, "phone": user_info.contact_phone_number})
        if results:
            t = PrettyTable(['ID', 'Username', 'Full Name', 'Phone'])
            t.align = "l"
            for r in results:
                t.add_row([r['id'], r['username'], r['full_name'], r['phone']])
            print(t)
            output = CommandOutput(data={"followings_phone": results})
            await self._save_output("fwingsnumber", output)
        else:
            pc.printout("Sorry! No results found :-(\n", pc.RED)

    async def _get_limit_input(self, item_type: str) -> int:
        inp = await asyncio.get_event_loop().run_in_executor(None, input, f"Do you want all {item_type}? y/n: ")
        if inp.lower() in ['y', 'yes']:
            return float('inf')
        elif inp.lower() in ['n', 'no']:
            while True:
                try:
                    num = int(input(f"How many {item_type}? "))
                    return num
                except ValueError:
                    pc.printout("Invalid integer!", pc.RED)
        else:
            pc.printout("Enter y/n!", pc.RED)
            return 0

    async def _get_all_medias(self) -> List[Any]:
        medias = []
        cursor = None
        while True:
            batch = self.client.user_medias(self.target_id, amount=100, cursor=cursor)
            medias.extend(batch)
            cursor = batch.cursor
            if not cursor:
                break
            await self.rate_limit()
        return medias

    async def _save_output(self, cmd: str, output: CommandOutput):
        if self.writeFile:
            txt_path = self.output_dir / f"{self.target}_{cmd}.txt"
            with open(txt_path, 'w') as f:
                f.write(str(output.data))
        if self.jsonDump:
            json_path = self.output_dir / f"{self.target}_{cmd}.json"
            with open(json_path, 'w') as f:
                json.dump(output.dict(), f, indent=4)
        logger.info(f"Output saved for {cmd}")

    async def check_private_profile(self) -> bool:
        if self.is_private and not self.following:
            pc.printout("Impossible: private profile\n", pc.RED)
            follow_inp = await asyncio.get_event_loop().run_in_executor(None, input, "Send follow request? [Y/N]: ")
            if follow_inp.lower() == 'y':
                self.client.user_follow(self.target_id)
                pc.printout("Follow request sent. Retry after acceptance.", pc.YELLOW)
            return True
        return False

    async def clear_cache(self):
        await self.redis.delete(self.session_key)
        if os.path.exists("config/settings.json"):
            open("config/settings.json", 'w').write("{}")
        logger.info("Cache purged into void")
        pc.printout("Cache cleared.\n", pc.GREEN)

    # Interactive shell async
    async def interactive_shell_async(self):
        logger.info("Pro shell awakened")
        printlogo()  # From main
        while True:
            cmd = await asyncio.get_event_loop().run_in_executor(None, input, "shadow> ")
            if cmd.lower() in ['quit', 'exit']:
                break
            await self.execute_command_async(cmd)

    async def execute_command_async(self, cmd: str):
        parts = cmd.split()
        action = parts[0].lower() if parts else ''
        await self.rate_limit()
        if action == 'info':
            await self.get_user_info()
        elif action == 'followers':
            await self.get_followers()
        elif action == 'followings':
            await self.get_followings()
        elif action == 'captions':
            await self.get_captions()
        elif action == 'hashtags':
            await self.get_hashtags()
        elif action == 'comments':
            await self.get_total_comments()
        elif action == 'commentdata':
            await self.get_comment_data()
        elif action == 'likes':
            await self.get_total_likes()
        elif action == 'mediatype':
            await self.get_media_type()
        elif action == 'photodes':
            await self.get_photo_description()
        elif action == 'photos':
            limit = int(parts[1]) if len(parts) > 1 else -1
            await self.get_user_photo(limit)
        elif action == 'propic':
            await self.get_user_propic()
        elif action == 'stories':
            await self.get_user_stories()
        elif action == 'addrs':
            await self.get_addrs()
        elif action == 'tagged':
            await self.get_people_tagged_by_user()
        elif action == 'wcommented':
            await self.get_people_who_commented()
        elif action == 'wtagged':
            await self.get_people_who_tagged()
        elif action == 'fwersemail':
            await self.get_fwersemail()
        elif action == 'fwingsemail':
            await self.get_fwingsemail()
        elif action == 'fwersnumber':
            await self.get_fwersnumber()
        elif action == 'fwingsnumber':
            await self.get_fwingsnumber()
        elif action == 'target':
            await self.change_target()
        elif action == 'cache':
            await self.clear_cache()
        elif action.startswith('file='):
            self.writeFile = action.split('=')[1].lower() == 'y'
            pc.printout(f"File output: {'enabled' if self.writeFile else 'disabled'}\n", pc.GREEN if self.writeFile else pc.RED)
        elif action.startswith('json='):
            self.jsonDump = action.split('=')[1].lower() == 'y'
            pc.printout(f"JSON export: {'enabled' if self.jsonDump else 'disabled'}\n", pc.GREEN if self.jsonDump else pc.RED)
        else:
            pc.printout(f"Unknown command: {action}. Type 'list' for help.\n", pc.RED)