"""Yuelly HTTP Client 模块，负责 RESTful API 通信。"""

import asyncio
import json
from typing import Any, Optional, TYPE_CHECKING

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import (
    LOGGER,
    STATUS_URL,
    COMMOND_URL,
    TOKEN_HEADER,
)

# 延迟导入以避免循环依赖
if TYPE_CHECKING:
    from .coordinator import YuellyDataCoordinator


class YuellyClient:
    """管理 Yuelly HTTP API 通信的客户端类。"""

    def __init__(self, hass: HomeAssistant, host: str, port: int, token: str = None):
        """初始化客户端。"""
        self.hass = hass
        self._host = host
        self._port = port
        self._token = token

        # 使用 Home Assistant 建议的 aiohttp 会话管理方式
        self._session = async_get_clientsession(hass)

        self.data = {}
        self.coordinator: Optional["YuellyDataCoordinator"] = None
        self._is_running = True

        LOGGER.debug(f"Yuelly HTTP Client initialized for {self._host}")

    def set_update_coordinator(self, coordinator: "YuellyDataCoordinator"):
        """设置数据更新协调器引用。"""
        self.coordinator = coordinator

    async def _async_make_request(self, url: str, payload: dict) -> Optional[Any]:
        """统一的请求处理方法，在 Header 中注入 Token。"""
        headers = {
            "Content-Type": "application/json",
            TOKEN_HEADER: self._token,  # 【关键】Token 放入请求头
        }

        try:
            async with self._session.post(
                url, headers=headers, json=payload, timeout=10
            ) as response:
                response.raise_for_status()
                result = await response.json()

                # 假设后台返回结构中 status 为 1 代表成功
                if result.get("status") == 1:
                    return result.get("data")

                LOGGER.error("API 业务错误: %s", result.get("msg", "未知错误"))
                return None

        except aiohttp.ClientError as err:
            LOGGER.error("请求 API 失败: %s", err)
        except asyncio.TimeoutError:
            LOGGER.error("请求 API 超时")
        except Exception as err:
            LOGGER.error("请求过程中发生意外错误: %s", err)

        return None

    # --- 核心方法：心跳/状态拉取 ---
    async def async_get_device_states(self) -> dict:
        """通过 HTTP 获取设备状态，数据结构与原 TCP 心跳包一致。"""
        device_ids = []
        if self.coordinator:
            device_ids = self.coordinator.get_known_device_protocols()

        payload = {
            "type": "heartbeatToken",
            "device_data": device_ids,
            "token": self._token,
        }
        new_data = await self._async_make_request(STATUS_URL, payload)

        if new_data:
            LOGGER.info(f"Received heartbeat data: {new_data}")
            if isinstance(new_data, list):
                for device in new_data:
                    device_id = device.get("id")
                    if device_id:
                        self.data[device_id] = device
            # 假设返回的是字典形式
            elif isinstance(new_data, dict):
                self.data.update(new_data)
        return self.data

    # --- 核心方法：发送命令 ---
    async def send_command(self, command: dict) -> bool:
        """发送控制指令，数据结构与原 TCP 指令一致。"""

        payload = command.copy()
        LOGGER.info(f"Preparing to send command to  {command}")
        result = await self._async_make_request(COMMOND_URL, payload["data"])
        if result is not None:
            LOGGER.info(f"Command successfully sent to  Response: {result}")
        else:
            LOGGER.error(f"Failed to send command to {command}")
        return result is not None

    async def shutdown(self):
        """停止客户端。"""
        self._is_running = False
        LOGGER.info("Yuelly HTTP Client shut down.")
