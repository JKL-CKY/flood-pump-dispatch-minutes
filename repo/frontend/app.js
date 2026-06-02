const API_BASE_URL = 'http://localhost:8000';

let currentMeetingId = null;
let currentMarkdownReport = '';
let sensorData = null;
let trendChart = null;
let selectedFile = null;

function updateTime() {
    const now = new Date();
    document.getElementById('current-time').textContent = now.toLocaleString('zh-CN');
}
setInterval(updateTime, 1000);
updateTime();

function showTab(tabName) {
    document.querySelectorAll('.tab-content').forEach(tab => tab.classList.add('hidden'));
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('bg-red-600', 'text-white');
        btn.classList.add('bg-white', 'text-gray-700');
    });
    
    document.getElementById(`${tabName}-tab`).classList.remove('hidden');
    document.getElementById(`tab-${tabName}`).classList.remove('bg-white', 'text-gray-700');
    document.getElementById(`tab-${tabName}`).classList.add('bg-red-600', 'text-white');
    
    if (tabName === 'reports') {
        loadReportsList();
    }
}

async function fetchSensorData() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/sensor-data`);
        sensorData = await response.json();
        updateDashboard(sensorData);
    } catch (error) {
        console.error('Failed to fetch sensor data:', error);
    }
}

function updateDashboard(data) {
    const avgRainfall = data.avg_rainfall || 0;
    const maxWaterLevel = data.max_water_level || 0;
    const warningLevel = data.warning_level || 2.0;
    
    document.getElementById('avg-rainfall').textContent = `${avgRainfall.toFixed(1)} mm/h`;
    const rainfallProgress = Math.min((avgRainfall / 150) * 100, 100);
    document.getElementById('rainfall-progress').style.width = `${rainfallProgress}%`;
    
    let rainfallStatus = '正常';
    let rainfallClass = 'text-green-600';
    if (avgRainfall > 100) {
        rainfallStatus = '严重';
        rainfallClass = 'text-red-600';
    } else if (avgRainfall > 50) {
        rainfallStatus = '警戒';
        rainfallClass = 'text-yellow-600';
    }
    document.getElementById('rainfall-status').textContent = rainfallStatus;
    document.getElementById('rainfall-status').className = `text-xs mt-2 ${rainfallClass}`;
    
    document.getElementById('max-water-level').textContent = `${maxWaterLevel.toFixed(2)} m`;
    const waterProgress = Math.min((maxWaterLevel / 3) * 100, 100);
    document.getElementById('water-level-progress').style.width = `${waterProgress}%`;
    
    let waterStatus = '正常';
    let waterClass = 'text-green-600';
    if (maxWaterLevel > warningLevel) {
        waterStatus = '超警戒';
        waterClass = 'text-red-600';
    } else if (maxWaterLevel > warningLevel * 0.8) {
        waterStatus = '接近警戒';
        waterClass = 'text-yellow-600';
    }
    document.getElementById('water-status').textContent = waterStatus;
    document.getElementById('water-status').className = `text-xs mt-2 ${waterClass}`;
    
    const pumpingStations = data.pumping_stations || [];
    const activePumps = pumpingStations.filter(p => p.status === '运行中').length;
    document.getElementById('active-pumps').textContent = `${activePumps} / ${pumpingStations.length}`;
    
    let overallRisk = '低';
    let riskClass = 'text-green-600';
    let riskBadge = 'status-success';
    let riskText = '正常';
    
    if (maxWaterLevel > warningLevel || avgRainfall > 100) {
        overallRisk = '严重';
        riskClass = 'text-red-600';
        riskBadge = 'status-danger';
        riskText = '紧急处理';
    } else if (maxWaterLevel > warningLevel * 0.8 || avgRainfall > 50) {
        overallRisk = '高';
        riskClass = 'text-orange-600';
        riskBadge = 'status-warning';
        riskText = '需要关注';
    } else if (avgRainfall > 30) {
        overallRisk = '中';
        riskClass = 'text-yellow-600';
        riskBadge = 'status-warning';
        riskText = '保持警惕';
    }
    
    document.getElementById('risk-level').textContent = overallRisk;
    document.getElementById('risk-level').className = `text-3xl font-bold ${riskClass}`;
    document.getElementById('risk-badge').className = `mt-2 px-3 py-1 rounded-full text-xs font-medium inline-block ${riskBadge}`;
    document.getElementById('risk-badge').textContent = riskText;
    
    updateRainfallGauges(data.rainfall_stations || []);
    updateWaterLevelStations(data.water_level_stations || []);
    updatePumpStations(pumpingStations);
    updateTrendChart(data);
}

function updateRainfallGauges(stations) {
    const container = document.getElementById('rainfall-gauges');
    container.innerHTML = stations.map(station => {
        const value = station.value || 0;
        const height = Math.min((value / 150) * 100, 100);
        let statusColor = 'bg-green-500';
        if (value > 100) statusColor = 'bg-red-500';
        else if (value > 50) statusColor = 'bg-yellow-500';
        
        return `
            <div class="text-center">
                <p class="text-sm font-medium text-gray-700 mb-2">${station.name}</p>
                <div class="relative h-32 w-full bg-gray-200 rounded-lg overflow-hidden">
                    <div class="rain-gauge absolute bottom-0 w-full" style="height: ${height}%"></div>
                    <div class="absolute inset-0 flex items-end justify-center pb-2">
                        <span class="text-white font-bold text-shadow">${value.toFixed(1)}</span>
                    </div>
                </div>
                <div class="mt-2">
                    <span class="inline-block w-3 h-3 rounded-full ${statusColor} mr-1"></span>
                    <span class="text-xs text-gray-600">${station.status || '正常'}</span>
                </div>
            </div>
        `;
    }).join('');
}

function updateWaterLevelStations(stations) {
    const container = document.getElementById('water-level-stations');
    container.innerHTML = stations.map(station => {
        const value = station.value || 0;
        const warningLevel = station.warning_level || 2.0;
        const percentage = (value / (warningLevel * 1.5)) * 100;
        let statusClass = 'status-success';
        if (value > warningLevel) statusClass = 'status-danger';
        else if (value > warningLevel * 0.8) statusClass = 'status-warning';
        
        return `
            <div class="p-4 rounded-lg border ${statusClass}">
                <div class="flex justify-between items-center mb-2">
                    <span class="font-medium">${station.name}</span>
                    <span class="text-lg font-bold">${value.toFixed(2)} m</span>
                </div>
                <div class="h-2 bg-gray-200 rounded-full overflow-hidden">
                    <div class="h-full bg-cyan-500 transition-all duration-500" style="width: ${Math.min(percentage, 100)}%"></div>
                </div>
                <div class="flex justify-between mt-1 text-xs text-gray-500">
                    <span>0</span>
                    <span>警戒: ${warningLevel}m</span>
                </div>
            </div>
        `;
    }).join('');
}

function updatePumpStations(stations) {
    const container = document.getElementById('pump-stations');
    container.innerHTML = stations.map(station => {
        const isRunning = station.status === '运行中';
        const statusColor = isRunning ? 'bg-green-500' : station.status === '准备启动' ? 'bg-yellow-500' : 'bg-gray-400';
        
        return `
            <div class="p-4 rounded-lg border border-gray-200 hover:border-blue-300 transition-colors">
                <div class="flex justify-between items-center">
                    <div class="flex items-center space-x-3">
                        <div class="w-12 h-12 rounded-full ${isRunning ? 'bg-green-100' : 'bg-gray-100'} flex items-center justify-center">
                            <svg class="w-6 h-6 ${isRunning ? 'text-green-600 animate-spin' : 'text-gray-400'}" style="${isRunning ? 'animation-duration: 2s;' : ''}" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15"/>
                            </svg>
                        </div>
                        <div>
                            <p class="font-medium text-gray-800">${station.name}</p>
                            <p class="text-sm text-gray-500">排水流量: ${station.flow_rate || 0} m³/h</p>
                        </div>
                    </div>
                    <div class="text-right">
                        <span class="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium ${isRunning ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}">
                            <span class="w-2 h-2 rounded-full ${statusColor} mr-2 ${isRunning ? 'animate-pulse' : ''}"></span>
                            ${station.status}
                        </span>
                    </div>
                </div>
            </div>
        `;
    }).join('');
}

function updateTrendChart(data) {
    const ctx = document.getElementById('trend-chart').getContext('2d');
    
    const labels = [];
    const rainfallData = [];
    const waterLevelData = [];
    
    const now = new Date();
    for (let i = 11; i >= 0; i--) {
        const time = new Date(now - i * 30 * 60 * 1000);
        labels.push(time.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' }));
        
        const baseRainfall = data.avg_rainfall || 50;
        const baseWaterLevel = data.max_water_level || 2.0;
        rainfallData.push(baseRainfall + (Math.random() - 0.5) * 20);
        waterLevelData.push(baseWaterLevel + (Math.random() - 0.5) * 0.3);
    }
    
    if (trendChart) {
        trendChart.destroy();
    }
    
    trendChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [
                {
                    label: '降雨量 (mm/h)',
                    data: rainfallData,
                    borderColor: '#3b82f6',
                    backgroundColor: 'rgba(59, 130, 246, 0.1)',
                    fill: true,
                    tension: 0.4,
                    yAxisID: 'y'
                },
                {
                    label: '水位 (m)',
                    data: waterLevelData,
                    borderColor: '#06b6d4',
                    backgroundColor: 'rgba(6, 182, 212, 0.1)',
                    fill: true,
                    tension: 0.4,
                    yAxisID: 'y1'
                }
            ]
        },
        options: {
            responsive: true,
            interaction: {
                mode: 'index',
                intersect: false
            },
            scales: {
                y: {
                    type: 'linear',
                    display: true,
                    position: 'left',
                    title: {
                        display: true,
                        text: '降雨量 (mm/h)'
                    }
                },
                y1: {
                    type: 'linear',
                    display: true,
                    position: 'right',
                    title: {
                        display: true,
                        text: '水位 (m)'
                    },
                    grid: {
                        drawOnChartArea: false
                    }
                }
            },
            plugins: {
                legend: {
                    position: 'top'
                }
            }
        }
    });
}

const dropZone = document.getElementById('drop-zone');
const audioFileInput = document.getElementById('audio-file');

dropZone.addEventListener('dragover', (e) => {
    e.preventDefault();
    dropZone.classList.add('border-blue-500', 'bg-blue-50');
});

dropZone.addEventListener('dragleave', () => {
    dropZone.classList.remove('border-blue-500', 'bg-blue-50');
});

dropZone.addEventListener('drop', (e) => {
    e.preventDefault();
    dropZone.classList.remove('border-blue-500', 'bg-blue-50');
    
    if (e.dataTransfer.files.length > 0) {
        handleFileSelect(e.dataTransfer.files[0]);
    }
});

audioFileInput.addEventListener('change', (e) => {
    if (e.target.files.length > 0) {
        handleFileSelect(e.target.files[0]);
    }
});

function handleFileSelect(file) {
    if (!file.type.startsWith('audio/')) {
        alert('请选择音频文件');
        return;
    }
    
    selectedFile = file;
    document.getElementById('file-info').classList.remove('hidden');
    document.getElementById('file-name').textContent = file.name;
    document.getElementById('file-size').textContent = formatFileSize(file.size);
    document.getElementById('process-btn').disabled = false;
}

function formatFileSize(bytes) {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function clearFile() {
    selectedFile = null;
    document.getElementById('file-info').classList.add('hidden');
    document.getElementById('audio-file').value = '';
    document.getElementById('process-btn').disabled = true;
    document.getElementById('processing-status').innerHTML = `
        <div class="text-center text-gray-500 py-8">
            <svg class="w-16 h-16 mx-auto text-gray-300 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
            </svg>
            <p>上传音频文件开始处理</p>
        </div>
    `;
    document.getElementById('results-section').classList.add('hidden');
}

async function processMeeting() {
    if (!selectedFile) return;
    
    const formData = new FormData();
    formData.append('audio_file', selectedFile);
    formData.append('apply_dereverberation', document.getElementById('enable-dereverb').checked);
    formData.append('enable_diarization', document.getElementById('enable-diarization').checked);
    
    document.getElementById('process-btn').disabled = true;
    document.getElementById('process-btn').innerHTML = `
        <svg class="w-5 h-5 inline mr-2 animate-spin" fill="none" viewBox="0 0 24 24">
            <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
            <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
        </svg>
        处理中...
    `;
    
    const statusContainer = document.getElementById('processing-status');
    statusContainer.innerHTML = `
        <div class="space-y-4">
            <div class="flex items-center space-x-3">
                <div class="w-8 h-8 rounded-full bg-blue-100 flex items-center justify-center">
                    <svg class="w-4 h-4 text-blue-600 animate-spin" fill="none" viewBox="0 0 24 24">
                        <circle class="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" stroke-width="4"></circle>
                        <path class="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"></path>
                    </svg>
                </div>
                <div>
                    <p class="font-medium">音频去混响处理</p>
                    <p class="text-sm text-gray-500">使用 librosa 处理机房混响...</p>
                </div>
            </div>
            <div class="flex items-center space-x-3 opacity-50">
                <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                    <span class="text-gray-400">2</span>
                </div>
                <div>
                    <p class="font-medium text-gray-400">语音转写</p>
                    <p class="text-sm text-gray-400">Whisper 模型处理中...</p>
                </div>
            </div>
            <div class="flex items-center space-x-3 opacity-50">
                <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                    <span class="text-gray-400">3</span>
                </div>
                <div>
                    <p class="font-medium text-gray-400">说话人识别</p>
                    <p class="text-sm text-gray-400">pyannote 识别角色...</p>
                </div>
            </div>
            <div class="flex items-center space-x-3 opacity-50">
                <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                    <span class="text-gray-400">4</span>
                </div>
                <div>
                    <p class="font-medium text-gray-400">智能摘要</p>
                    <p class="text-sm text-gray-400">OpenAI 生成调度指令...</p>
                </div>
            </div>
            <div class="flex items-center space-x-3 opacity-50">
                <div class="w-8 h-8 rounded-full bg-gray-100 flex items-center justify-center">
                    <span class="text-gray-400">5</span>
                </div>
                <div>
                    <p class="font-medium text-gray-400">发送报告</p>
                    <p class="text-sm text-gray-400">邮件发送至防汛办...</p>
                </div>
            </div>
        </div>
    `;
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/process-meeting`, {
            method: 'POST',
            body: formData
        });
        
        if (!response.ok) {
            throw new Error('处理失败');
        }
        
        const result = await response.json();
        currentMeetingId = result.meeting_id;
        
        statusContainer.innerHTML = `
            <div class="space-y-4">
                <div class="flex items-center space-x-3">
                    <div class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
                        <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                    </div>
                    <div>
                        <p class="font-medium text-green-700">音频去混响处理完成</p>
                    </div>
                </div>
                <div class="flex items-center space-x-3">
                    <div class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
                        <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                    </div>
                    <div>
                        <p class="font-medium text-green-700">语音转写完成</p>
                    </div>
                </div>
                <div class="flex items-center space-x-3">
                    <div class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
                        <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                    </div>
                    <div>
                        <p class="font-medium text-green-700">说话人识别完成</p>
                    </div>
                </div>
                <div class="flex items-center space-x-3">
                    <div class="w-8 h-8 rounded-full bg-green-100 flex items-center justify-center">
                        <svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/>
                        </svg>
                    </div>
                    <div>
                        <p class="font-medium text-green-700">智能摘要完成</p>
                    </div>
                </div>
                <div class="flex items-center space-x-3">
                    <div class="w-8 h-8 rounded-full ${result.email_sent ? 'bg-green-100' : 'bg-yellow-100'} flex items-center justify-center">
                        ${result.email_sent ? 
                            '<svg class="w-4 h-4 text-green-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M5 13l4 4L19 7"/></svg>' :
                            '<svg class="w-4 h-4 text-yellow-600" fill="none" stroke="currentColor" viewBox="0 0 24 24"><path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"/></svg>'
                        }
                    </div>
                    <div>
                        <p class="font-medium ${result.email_sent ? 'text-green-700' : 'text-yellow-700'}">
                            ${result.email_sent ? '报告邮件已发送' : '报告生成完成，可手动发送'}
                        </p>
                    </div>
                </div>
            </div>
            <div class="mt-6 p-4 bg-blue-50 rounded-lg">
                <p class="text-sm text-blue-700">
                    <strong>会议编号:</strong> ${result.meeting_id}
                </p>
                <p class="text-sm text-blue-700 mt-1">
                    <strong>转写预览:</strong> ${result.transcript_preview}
                </p>
            </div>
        `;
        
        displayResults(result);
        
    } catch (error) {
        console.error('Processing error:', error);
        statusContainer.innerHTML = `
            <div class="text-center text-red-500 py-8">
                <svg class="w-16 h-16 mx-auto text-red-300 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
                </svg>
                <p class="font-medium">处理失败</p>
                <p class="text-sm">${error.message}</p>
            </div>
        `;
    } finally {
        document.getElementById('process-btn').disabled = false;
        document.getElementById('process-btn').innerHTML = `
            <svg class="w-5 h-5 inline mr-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M14.752 11.168l-3.197-2.132A1 1 0 0010 9.87v4.263a1 1 0 001.555.832l3.197-2.132a1 1 0 000-1.664z"/>
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M21 12a9 9 0 11-18 0 9 9 0 0118 0z"/>
            </svg>
            重新处理
        `;
    }
}

function displayResults(result) {
    document.getElementById('results-section').classList.remove('hidden');
    
    const summary = result.summary;
    
    document.getElementById('meeting-summary').innerHTML = `
        <div class="mb-4">
            <h4 class="font-semibold text-gray-800 mb-2">会议概况</h4>
            <p class="text-gray-600">${summary.meeting_summary}</p>
        </div>
        <div>
            <h4 class="font-semibold text-gray-800 mb-2">关键决策</h4>
            <ul class="list-disc list-inside space-y-1 text-gray-600">
                ${summary.key_decisions.map(d => `<li>${d}</li>`).join('')}
            </ul>
        </div>
    `;
    
    document.getElementById('pump-sequence').innerHTML = summary.pump_activation_sequence.map((pump, index) => `
        <div class="p-3 rounded-lg border-l-4 ${index === 0 ? 'border-red-500 bg-red-50' : 'border-yellow-500 bg-yellow-50'}">
            <div class="flex justify-between items-start">
                <div>
                    <span class="inline-block px-2 py-1 text-xs font-medium rounded ${index === 0 ? 'bg-red-200 text-red-800' : 'bg-yellow-200 text-yellow-800'}">
                        优先级 ${pump.priority}
                    </span>
                    <p class="font-medium mt-1">${pump.station} - ${pump.pump_number}</p>
                </div>
                <span class="px-3 py-1 rounded-full text-sm font-medium ${pump.action === '启动' ? 'bg-green-100 text-green-800' : 'bg-gray-100 text-gray-800'}">
                    ${pump.action}
                </span>
            </div>
            <p class="text-sm text-gray-600 mt-2">${pump.reason}</p>
        </div>
    `).join('');
    
    document.getElementById('evacuation-recommendations').innerHTML = summary.evacuation_recommendations.map(rec => {
        const urgencyColors = {
            '紧急': 'border-red-500 bg-red-50',
            '高': 'border-orange-500 bg-orange-50',
            '中': 'border-yellow-500 bg-yellow-50',
            '低': 'border-green-500 bg-green-50'
        };
        const badgeColors = {
            '紧急': 'bg-red-200 text-red-800',
            '高': 'bg-orange-200 text-orange-800',
            '中': 'bg-yellow-200 text-yellow-800',
            '低': 'bg-green-200 text-green-800'
        };
        
        return `
            <div class="p-3 rounded-lg border-l-4 ${urgencyColors[rec.urgency] || urgencyColors['中']}">
                <div class="flex justify-between items-start">
                    <p class="font-medium">${rec.area}</p>
                    <span class="px-2 py-1 text-xs font-medium rounded ${badgeColors[rec.urgency] || badgeColors['中']}">
                        ${rec.urgency}
                    </span>
                </div>
                <p class="text-sm text-gray-600 mt-1">${rec.action}</p>
                <p class="text-xs text-gray-500 mt-1">${rec.reason}</p>
            </div>
        `;
    }).join('');
    
    fetchReportData(currentMeetingId);
}

async function fetchReportData(meetingId) {
    try {
        const response = await fetch(`${API_BASE_URL}/api/report/${meetingId}/markdown`);
        const data = await response.json();
        currentMarkdownReport = data.markdown;
    } catch (error) {
        console.error('Failed to fetch report:', error);
    }
}

function downloadMarkdown() {
    if (!currentMarkdownReport) return;
    
    const blob = new Blob([currentMarkdownReport], { type: 'text/markdown' });
    const url = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = `${currentMeetingId}_report.md`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
}

async function sendEmailReport() {
    if (!currentMeetingId) return;
    
    try {
        const response = await fetch(`${API_BASE_URL}/api/send-report/${currentMeetingId}`, {
            method: 'POST'
        });
        const result = await response.json();
        
        if (result.success) {
            alert('报告邮件已成功发送至防汛办！');
        } else {
            alert('邮件发送失败，请稍后重试');
        }
    } catch (error) {
        console.error('Failed to send email:', error);
        alert('邮件发送失败');
    }
}

async function loadReportsList() {
    try {
        const response = await fetch(`${API_BASE_URL}/api/meetings`);
        const data = await response.json();
        
        const container = document.getElementById('reports-list');
        
        if (data.meetings.length === 0) {
            container.innerHTML = `
                <div class="text-center text-gray-500 py-8">
                    <svg class="w-16 h-16 mx-auto text-gray-300 mb-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"/>
                    </svg>
                    <p>暂无历史报告</p>
                </div>
            `;
            return;
        }
        
        const riskColors = {
            '低': 'bg-green-100 text-green-800',
            '中': 'bg-yellow-100 text-yellow-800',
            '高': 'bg-orange-100 text-orange-800',
            '严重': 'bg-red-100 text-red-800'
        };
        
        container.innerHTML = data.meetings.map(meeting => `
            <div class="p-4 rounded-lg border border-gray-200 hover:border-blue-300 transition-colors cursor-pointer" onclick="viewMeetingDetail('${meeting.meeting_id}')">
                <div class="flex justify-between items-start">
                    <div>
                        <p class="font-medium text-gray-800">${meeting.meeting_id}</p>
                        <p class="text-sm text-gray-500">${meeting.audio_filename || '无文件名'}</p>
                        <p class="text-xs text-gray-400 mt-1">${meeting.created_at}</p>
                    </div>
                    <span class="px-3 py-1 rounded-full text-sm font-medium ${riskColors[meeting.risk_level] || riskColors['中']}">
                        ${meeting.risk_level}
                    </span>
                </div>
            </div>
        `).join('');
    } catch (error) {
        console.error('Failed to load reports:', error);
    }
}

function viewMeetingDetail(meetingId) {
    window.open(`${API_BASE_URL}/api/meetings/${meetingId}`, '_blank');
}

fetchSensorData();
setInterval(fetchSensorData, 30000);
