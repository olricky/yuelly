"""Yuelly 集成的数据更新协调器。"""

import asyncio
from datetime import timedelta
from typing import Any, Awaitable, Callable, Dict, Optional, Set

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, HEARTBEAT_INTERVAL, LOGGER
from .client import YuellyClient

# 定义不同平台添加实体的方法字典
AddEntitiesCallbacks = Dict[str, Optional[Callable[[list[Any]], Awaitable[None]]]]


class YuellyDataCoordinator(DataUpdateCoordinator):
    """管理从 YuellyClient 主动轮询数据的协调器。"""

    def __init__(self, hass: HomeAssistant, client: YuellyClient):
        """初始化协调器。"""
        self.client = client

        # 【修改】将 update_interval 设为定时轮询频率
        # 使用 const.py 中的 HEARTBEAT_INTERVAL (例如 6 秒)
        update_interval = timedelta(seconds=HEARTBEAT_INTERVAL)

        super().__init__(
            hass,
            LOGGER,
            name=DOMAIN,
            update_interval=update_interval,
        )

        # 存储各平台的添加实体回调
        self._async_add_entities: AddEntitiesCallbacks = {
            Platform.SWITCH: None,
            Platform.SENSOR: None,
            Platform.NUMBER: None,
            Platform.SELECT: None,
        }
        self._known_device_ids: Set[str] = set()

        # 仍然让客户端持有引用，以便客户端获取已知设备列表
        self.client.set_update_coordinator(self)

    def set_entity_adder(
        self,
        platform: str,
        async_add_entities_func: Callable[[list[Any]], Awaitable[None]],
    ):
        """由各平台调用，注册添加实体的回调函数。"""
        self._async_add_entities[platform] = async_add_entities_func
        # 初始加载时，记录当前已有的设备，防止重复添加
        if self.data:
            self._known_device_ids.update(self.data.keys())

    async def _async_update_data(self):
        """轮询核心方法：定期从 API 获取最新数据。"""
        try:
            # 1. 主动调用 client 的 HTTP 方法获取数据
            # 这个方法会按照您之前的逻辑返回一个包含设备状态的字典
            new_data = await self.client.async_get_device_states()

            if not new_data:
                # 如果没有数据，且是第一次运行，抛出异常
                if not self.data:
                    raise UpdateFailed("未能从服务器获取到任何设备数据")
                return self.data  # 否则保持旧数据

            # 2. 检查是否有新发现的设备
            await self._async_check_for_new_devices(new_data)

            return new_data

        except Exception as err:
            raise UpdateFailed(f"通信过程中出错: {err}") from err

    async def _async_check_for_new_devices(self, current_data: dict):
        """检查是否有新设备 ID，并触发动态实体发现。"""

        # 检查是否有任何平台的回调已就绪
        if not any(self._async_add_entities.values()):
            return

        # 导入实体类（延迟导入避免循环依赖）
        from .switch import YuellySwitch
        from .sensor import YuellyTemperatureSensor
        from .number import YuellyTemperatureNumber
        from .select import YuellyModeSelect

        new_switch_entities = []
        new_sensor_entities = []
        new_number_entities = []
        new_select_entities = []

        for device_id, device_data in current_data.items():
            if device_id not in self._known_device_ids:
                LOGGER.info(f"发现新设备: {device_id}，正在添加实体...")

                # 总是尝试添加开关
                new_switch_entities.append(YuellySwitch(self, device_id))

                # 检查字段动态添加传感器和控制器
                if device_data.get("temp") is not None:
                    new_sensor_entities.append(YuellyTemperatureSensor(self, device_id))

                if device_data.get("setTemp") is not None:
                    new_number_entities.append(YuellyTemperatureNumber(self, device_id))

                if (
                    device_data.get("mode") is not None
                    and device_data.get("modeList") is not None
                ):
                    new_select_entities.append(YuellyModeSelect(self, device_id))

                self._known_device_ids.add(device_id)

        # 调度各平台的添加任务
        tasks = []
        if new_switch_entities and self._async_add_entities[Platform.SWITCH]:
            tasks.append(
                self._async_add_new_entities(Platform.SWITCH, new_switch_entities)
            )

        if new_sensor_entities and self._async_add_entities[Platform.SENSOR]:
            tasks.append(
                self._async_add_new_entities(Platform.SENSOR, new_sensor_entities)
            )

        if new_number_entities and self._async_add_entities[Platform.NUMBER]:
            tasks.append(
                self._async_add_new_entities(Platform.NUMBER, new_number_entities)
            )

        if new_select_entities and self._async_add_entities[Platform.SELECT]:
            tasks.append(
                self._async_add_new_entities(Platform.SELECT, new_select_entities)
            )

        if tasks:
            await asyncio.gather(*tasks)

    async def _async_add_new_entities(self, platform: str, new_entities: list[Any]):
        """执行指定平台的实体添加回调。"""
        callback_func = self._async_add_entities[platform]
        if callback_func:
            await callback_func(new_entities)

    def get_known_device_protocols(self) -> list[dict]:
        """返回已知的设备 ID 与协议列表（供 Client 构造心跳包使用）。"""
        device_data_list = []
        # 使用 self.data (协调器当前缓存的数据)
        target_data = self.data if self.data else {}
        for device_id, device_data in target_data.items():
            protocal_value = device_data.get("protocal", 0)
            device_data_list.append({"id": device_id, "protocal": protocal_value})
        return device_data_list
