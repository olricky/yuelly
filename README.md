# Yuelly Service for Home Assistant

Home Assistant integration for **Yuelly Service**, allowing you to monitor agricultural machinery and intelligent dashboard data via the **Mini-Clouds** platform.

## Features
* **Simple Setup**: No complex YAML configuration. Just log in with your Mini-Clouds account.
* **Real-time Monitoring**: Track device status, sensor data, and operational metrics directly in Home Assistant.
* **Auto-Discovery**: Automatically fetches all devices associated with your account.

## Installation

### Method 1: HACS (Recommended)
1. Open **HACS** in your Home Assistant instance.
2. Click on **Integrations**.
3. Click the three dots in the top right corner and select **Custom repositories**.
4. Paste `https://github.com/olricky/yuelly` into the Repository field and select **Integration** as the category.
5. Click **Add**, then find **Yuelly** and click **Download**.
6. Restart Home Assistant.

### Method 2: Manual
1. Download the latest release.
2. Copy the `custom_components/yuelly` directory into your Home Assistant `config/custom_components/` directory.
3. Restart Home Assistant.

## Configuration

1. Navigate to **Settings** > **Devices & Services**.
2. Click **Add Integration** in the bottom right.
3. Search for **Yuelly**.
4. Enter your **Mini-Clouds** credentials:
   * **Username**: Your registered mobile number or email.
   * **Password**: Your account password.
5. Your devices will be automatically discovered and added as entities.

## Supported Entities
* **Sensors**: Battery voltage, GPS location, work hours, and monitoring status.
* **Binary Sensors**: Online/Offline connectivity status.

## Disclaimer
This integration is not affiliated with or endorsed by the official Yuelly or Mini-Clouds team. It is intended for personal use and monitoring of your own agricultural equipment.

---
*Developed by [olricky](https://github.com/olricky)*