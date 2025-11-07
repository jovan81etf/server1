from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
import sqlite3
from datetime import datetime
import os

app = Flask(__name__)
CORS(app)

DB_NAME = 'sensor_data.db'


def init_db():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS sensor_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT,
                    temp REAL,
                    hum REAL,
                    pres REAL,
                    lux REAL,
                    alt REAL
                )''')
    conn.commit()
    conn.close()


@app.route('/data', methods=['POST'])
def receive_data():
    data = request.json
    if not data:
        return jsonify({'status': 'fail', 'reason': 'No JSON'}), 400

    try:
        temp = float(data.get('temp', 0))
        hum = float(data.get('hum', 0))
        pres = float(data.get('pres', 0))
        lux = float(data.get('lux', 0))
        alt = float(data.get('alt', 0))
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        conn = sqlite3.connect(DB_NAME)
        c = conn.cursor()
        c.execute(
            "INSERT INTO sensor_data (timestamp, temp, hum, pres, lux, alt) VALUES (?, ?, ?, ?, ?, ?)",
            (timestamp, temp, hum, pres, lux, alt)
        )
        conn.commit()
        conn.close()

        return jsonify({'status': 'success'}), 200
    except Exception as e:
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/data_http', methods=['POST'])
def receive_data_http():
    return receive_data()


@app.route('/latest')
def latest_data():
    conn = sqlite3.connect(DB_NAME)
    c = conn.cursor()
    c.execute("SELECT timestamp, temp, hum, pres, lux, alt FROM sensor_data ORDER BY id DESC LIMIT 50")
    rows = c.fetchall()
    conn.close()
    rows.reverse()
    return jsonify(rows)


@app.route('/chart')
def chart_page():
    return render_template_string('''
    <!DOCTYPE html>
    <html>
    <head>
        <title>Live Sensor Charts</title>
        <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    </head>
    <body>
        <h2>Live Sensor Data (Last 50 Readings)</h2>

        <div>
            <h3>Temperature (°C)</h3>
            <canvas id="tempChart" width="800" height="300"></canvas>
        </div>
        <div>
            <h3>Humidity (%)</h3>
            <canvas id="humChart" width="800" height="300"></canvas>
        </div>
        <div>
            <h3>Pressure (hPa)</h3>
            <canvas id="presChart" width="800" height="300"></canvas>
        </div>
        <div>
            <h3>Luminance (lux)</h3>
            <canvas id="luxChart" width="800" height="300"></canvas>
        </div>
        <div>
            <h3>Altitude (m)</h3>
            <canvas id="altChart" width="800" height="300"></canvas>
        </div>

        <script>
            let charts = {};

            function createChart(ctxId, label, color) {
                const ctx = document.getElementById(ctxId).getContext('2d');
                return new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: label,
                            data: [],
                            borderWidth: 2,
                            borderColor: color,
                            fill: false,
                            tension: 0.1
                        }]
                    },
                    options: {
                        responsive: true,
                        animation: false,
                        scales: {
                            x: { ticks: { maxTicksLimit: 10 } },
                            y: { beginAtZero: false }
                        }
                    }
                });
            }

            function initCharts() {
                charts.temp = createChart('tempChart', 'Temperature', 'red');
                charts.hum = createChart('humChart', 'Humidity', 'blue');
                charts.pres = createChart('presChart', 'Pressure', 'green');
                charts.lux = createChart('luxChart', 'Luminance', 'orange');
                charts.alt = createChart('altChart', 'Altitude', 'purple');
            }

            async function fetchDataAndUpdateCharts() {
                const response = await fetch('/latest');
                const data = await response.json();
                const labels = data.map(row => row[0]);
                const temps = data.map(row => row[1]);
                const hums = data.map(row => row[2]);
                const press = data.map(row => row[3]);
                const luxs = data.map(row => row[4]);
                const alts = data.map(row => row[5]);

                charts.temp.data.labels = labels;
                charts.temp.data.datasets[0].data = temps;
                charts.temp.update();

                charts.hum.data.labels = labels;
                charts.hum.data.datasets[0].data = hums;
                charts.hum.update();

                charts.pres.data.labels = labels;
                charts.pres.data.datasets[0].data = press;
                charts.pres.update();

                charts.lux.data.labels = labels;
                charts.lux.data.datasets[0].data = luxs;
                charts.lux.update();

                charts.alt.data.labels = labels;
                charts.alt.data.datasets[0].data = alts;
                charts.alt.update();
            }

            initCharts();
            fetchDataAndUpdateCharts();
            setInterval(fetchDataAndUpdateCharts, 5000);
        </script>
    </body>
    </html>
    ''')


if __name__ == '__main__':
    init_db()
    port = int(os.environ.get("PORT", 5000))
    app.run(host='0.0.0.0', port=port)
