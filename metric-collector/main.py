import os
import time
import requests
import aiohttp
import asyncio
import json
SERVICES_TO_MONITOR = []
METRICS_ENDPOINT = "metrics"


def to_line_protocol(results):
    for data in results:
        if not data:
            continue
        ts_ns = int(data['timestamp'] * 1e9)
        lines = []

        for core in data['cpu']['cpu_per_core']:
            lines.append(
                f"cpu_usage,cpu={core['cpu']} idle_seconds={core['idle_seconds']},"
                f"system_seconds={core['system_seconds']},user_seconds={core['user_seconds']} {ts_ns}"
            )

        la = data['cpu']['load_average']
        lines.append(
            f"load_average 1m={la['1m']},5m={la['5m']},15m={la['15m']} {ts_ns}"
        )

        for disk, stats in data['disk']['disk_io_counters'].items():
            if any(stats.values()):
                fields = ','.join(f"{k}={v}" for k, v in stats.items())
                lines.append(f"disk_io,disk={disk} {fields} {ts_ns}")

        for path, fs in data['disk']['filesystem_usage'].items():
            fields = ','.join(f"{k}={json.dumps(v) if isinstance(v, str) else v}" for k, v in fs.items())
            lines.append(f"filesystem,path={path} {fields} {ts_ns}")

        mem = data['memory']
        lines.append(
            f"memory total_bytes={mem['total_bytes']},used_bytes={mem['used_bytes']},"
            f"available_bytes={mem['available_bytes']},percent_used={mem['percent_used']},"
            f"swap_total_bytes={mem['swap_total_bytes']},swap_used_bytes={mem['swap_used_bytes']} {ts_ns}"
        )

        for iface, stats in data['network'].items():
            if any(stats.values()):
                fields = ','.join(f"{k}={v}" for k, v in stats.items())
                lines.append(f"network_io,interface={iface} {fields} {ts_ns}")

        sys = data['system']
        lines.append(
            f"system_info boot_time_timestamp={sys['boot_time_timestamp']},"
            f"uptime_seconds={sys['uptime_seconds']},processes_running={sys['processes_running']},"
            f"users_logged_in={sys['users_logged_in']} {ts_ns}"
        )
        url = "http://influxdb:8086/api/v2/write?org=my-org&bucket=my-bucket&precision=ns"
        headers = {
            'content-type': 'text/plain',
            'Authorization': f'Token {os.environ["INFLUXDB_TOKEN"]}'
        }
        response = requests.request("POST", url, headers=headers, data='\n'.join(lines))
        response.raise_for_status()


async def get_service_urls():
    async with aiohttp.ClientSession() as session:
        url = "http://consul:8500/v1/catalog/service/flask-service"
        async with session.get(url) as resp:
            services = await resp.json()
            SERVICES_TO_MONITOR.clear()  # Clear previous list
            for service in services:
                SERVICES_TO_MONITOR.append(f"http://{service['ServiceAddress']}:{service['ServicePort']}")


def get_services_in_group(group_size=1):
    total = len(SERVICES_TO_MONITOR)
    for i in range(0, total, group_size):
        yield SERVICES_TO_MONITOR[i: i + group_size]


async def send_request(session, url):
    try:
        async with session.get(url) as resp:
            metrics = await resp.json()
            print(f"Connecting {url}")
            return metrics
    except Exception as e:
        print(f"Error fetching {url}: {e}")
        return None


async def collect_metrics(services):
    async with aiohttp.ClientSession() as session:
        tasks = [
            asyncio.create_task(send_request(session, f"{service}/{METRICS_ENDPOINT}"))
            for service in services
        ]
        return await asyncio.gather(*tasks)


async def main():
    await asyncio.sleep(5)
    await get_service_urls()

    while True:
        all_results = []
        for service_group in get_services_in_group():
            group_results = await collect_metrics(service_group)
            if group_results:
                all_results.extend(group_results)
        to_line_protocol(all_results)
        await asyncio.sleep(10)


try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("Stopped by user (Ctrl+C)")
