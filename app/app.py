
import time
import psutil
from flask import Flask, request, jsonify, Response

app = Flask(__name__)


def get_cpu_metrics():
    cpu_times = psutil.cpu_times(percpu=True)
    cpu_data = []
    for i, cpu in enumerate(cpu_times):
        cpu_data.append({
            'cpu': f'cpu{i}',
            'user_seconds': cpu.user,
            'system_seconds': cpu.system,
            'idle_seconds': cpu.idle,
            # Add other CPU modes as needed (iowait, irq, etc.)
        })
    load_avg = psutil.getloadavg()
    return {
        'cpu_per_core': cpu_data,
        'load_average': {
            '1m': load_avg[0],
            '5m': load_avg[1],
            '15m': load_avg[2]
        }
    }


def get_memory_metrics():
    mem = psutil.virtual_memory()
    return {
        'total_bytes': mem.total,
        'available_bytes': mem.available,
        'used_bytes': mem.used,
        'percent_used': mem.percent,
        'swap_total_bytes': psutil.swap_memory().total,
        'swap_used_bytes': psutil.swap_memory().used,
    }


def get_disk_metrics():
    disk_io = psutil.disk_io_counters(perdisk=True)
    disk_data = {}
    for device, stats in disk_io.items():
        disk_data[device] = {
            'read_bytes_total': stats.read_bytes,
            'write_bytes_total': stats.write_bytes,
            'read_count_total': stats.read_count,
            'write_count_total': stats.write_count,
        }

    # Filesystem usage
    partitions = psutil.disk_partitions(all=False)
    filesystem_data = {}
    for p in partitions:
        try:
            usage = psutil.disk_usage(p.mountpoint)
            filesystem_data[p.mountpoint] = {
                'total_bytes': usage.total,
                'used_bytes': usage.used,
                'free_bytes': usage.free,
                'percent_used': usage.percent,
                'fstype': p.fstype
            }
        except Exception as e:
            print(f"Could not get usage for {p.mountpoint}: {e}")
            continue

    return {
        'disk_io_counters': disk_data,
        'filesystem_usage': filesystem_data
    }


def get_network_metrics():
    net_io = psutil.net_io_counters(pernic=True)
    network_data = {}
    for interface, stats in net_io.items():
        network_data[interface] = {
            'receive_bytes_total': stats.bytes_recv,
            'transmit_bytes_total': stats.bytes_sent,
            'receive_packets_total': stats.packets_recv,
            'transmit_packets_total': stats.packets_sent,
            'receive_errors_total': stats.errin,
            'transmit_errors_total': stats.errout,
        }
    return network_data


def get_system_metrics():
    return {
        'uptime_seconds': time.time() - psutil.boot_time(),
        'boot_time_timestamp': psutil.boot_time(),
        'users_logged_in': len(psutil.users()),
        'processes_running': len(psutil.pids()),
        # Add more general system stats as needed
    }


@app.route('/metrics')  # You can choose any path, /metrics is descriptive
def metrics_json():
    all_metrics = {
        'timestamp': time.time(),  # Add a timestamp for when this data was collected
        'cpu': get_cpu_metrics(),
        'memory': get_memory_metrics(),
        'disk': get_disk_metrics(),
        'network': get_network_metrics(),
        'system': get_system_metrics(),
        # Add other metric categories here
    }
    return jsonify(all_metrics)


@app.route('/health')
def hello():
    return "OK", 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
