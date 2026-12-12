"""手动触发 SunLogin 功耗查询的按钮平台。

为了节省插座 SIM 卡流量，功耗/电量查询不再定时轮询（见 sunlogin.py），
改由用户在 HA 界面点击按钮时按需发起一次查询。
仅对支持计电量的型号（C2/C4/C1-2/P1/P1Pro/P4/P8 等）生成按钮。
"""
import logging
import re

from homeassistant.components.button import ButtonEntity, ButtonEntityDescription

from .const import DOMAIN, CONFIG, SL_DEVICES
from .sunlogin import DP_POWER

_LOGGER = logging.getLogger(__name__)

BUTTON_REFRESH_ELECTRIC = "refresh_electric"
BUTTON_REFRESH_CONSUMES = "refresh_consumes"

BUTTON_TYPES = {
    BUTTON_REFRESH_ELECTRIC: ButtonEntityDescription(
        key=BUTTON_REFRESH_ELECTRIC,
        translation_key=BUTTON_REFRESH_ELECTRIC,
        icon="mdi:flash",
    ),
    BUTTON_REFRESH_CONSUMES: ButtonEntityDescription(
        key=BUTTON_REFRESH_CONSUMES,
        translation_key=BUTTON_REFRESH_CONSUMES,
        icon="mdi:counter",
    ),
}


async def async_setup_entry(hass, config_entry, async_add_entities):
    """按 config entry 为每台计电量设备创建手动刷新按钮。"""
    entities = []
    for device in hass.data[DOMAIN][CONFIG][config_entry.entry_id][SL_DEVICES]:
        # 没有 power 传感器的型号（C1/C1Pro/P2）不生成按钮
        if DP_POWER not in device.entities.get("sensor", []):
            continue
        for button_id, description in BUTTON_TYPES.items():
            entities.append(DeviceButton(device, button_id, description))

    async_add_entities(entities)


class DeviceButton(ButtonEntity):
    """按下时发起一次功耗查询的按钮。"""

    _attr_has_entity_name = True

    def __init__(self, device, button_id, description):
        """初始化按钮。"""
        self.device = device
        self.button_id = button_id
        self.entity_description = description
        # 型号可能含大写或连字符（如 C4-V2/P8Pro），entity_id 必须仅含 [a-z0-9_]
        self.entity_id = (
            f"button.{re.sub(r'\W+', '_', device.model.lower())}_{device.sn}_{button_id}"
        )
        _LOGGER.debug("Initialized button [%s]", self.entity_id)

    async def async_press(self):
        """Handle the button press: 按需发起一次查询。"""
        if self.button_id == BUTTON_REFRESH_ELECTRIC:
            await self.device.async_electric_update()
        elif self.button_id == BUTTON_REFRESH_CONSUMES:
            await self.device.async_power_consumes_update()

    @property
    def device_info(self):
        """Return device information for the device registry."""
        return {
            "identifiers": {(DOMAIN, self.device.sn)},
            "name": self.device.name,
            "manufacturer": "SunLogin",
            "model": self.device.model,
            "sw_version": self.device.fw_version,
        }

    @property
    def unique_id(self):
        """Return unique device identifier."""
        return f"sunlogin_{self.device.sn}_{self.button_id}"

    @property
    def available(self):
        """Return if device is available or not."""
        return bool(self.device._available)
