import { useState, useEffect, useRef, useCallback } from 'react';

export function useLiveCrowd() {
  const [liveState, setLiveState] = useState(null);
  const [isConnected, setIsConnected] = useState(false);
  const [activeHorizon, setActiveHorizon] = useState('NOW'); // 'NOW', '1', '3', '5'
  const [selectedZoneId, setSelectedZoneId] = useState('zone_a');
  const [activeCamId, setActiveCamId] = useState('zone_a');
  const [scenarios, setScenarios] = useState([]);
  const [camData, setCamData] = useState(null);
  const wsRef = useRef(null);

  // Load scenarios on mount
  useEffect(() => {
    fetch('/api/scenarios')
      .then(r => r.json())
      .then(data => setScenarios(data))
      .catch(err => console.warn('Could not load scenarios:', err));
  }, []);

  // Fetch camera feed metadata for active zone
  const fetchCamFeed = useCallback((zoneId) => {
    fetch(`/api/camera/${zoneId}`)
      .then(r => r.json())
      .then(data => setCamData(data))
      .catch(err => console.warn('Cam fetch failed:', err));
  }, []);

  useEffect(() => {
    fetchCamFeed(activeCamId);
    const interval = setInterval(() => fetchCamFeed(activeCamId), 1000);
    return () => clearInterval(interval);
  }, [activeCamId, fetchCamFeed]);

  // WebSocket Connection
  useEffect(() => {
    let reconnectTimer;
    const connectWs = () => {
      const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
      const host = window.location.host;
      // In dev with proxy or direct
      const wsUrl = `${protocol}//${host}/ws/live`;

      const ws = new WebSocket(wsUrl);
      wsRef.current = ws;

      ws.onopen = () => {
        setIsConnected(true);
      };

      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          setLiveState(data);
        } catch (e) {
          console.error('Failed to parse WebSocket frame:', e);
        }
      };

      ws.onerror = (err) => {
        console.warn('WebSocket error, retrying...', err);
        setIsConnected(false);
      };

      ws.onclose = () => {
        setIsConnected(false);
        reconnectTimer = setTimeout(connectWs, 2000);
      };
    };

    connectWs();

    // Fallback polling if WS is down
    const pollInterval = setInterval(() => {
      if (!wsRef.current || wsRef.current.readyState !== WebSocket.OPEN) {
        fetch('/api/state')
          .then(r => r.json())
          .then(data => setLiveState(data))
          .catch(() => {});
      }
    }, 2000);

    return () => {
      clearTimeout(reconnectTimer);
      clearInterval(pollInterval);
      if (wsRef.current) wsRef.current.close();
    };
  }, []);

  const sendWsCommand = useCallback((cmd) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify(cmd));
    }
  }, []);

  const setMode = useCallback((mode) => {
    sendWsCommand({ action: 'SET_MODE', mode });
    fetch('/api/mode', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ mode })
    }).catch(() => {});
  }, [sendWsCommand]);

  const setScenario = useCallback((scenario) => {
    sendWsCommand({ action: 'SET_SCENARIO', scenario });
    fetch('/api/scenarios/select', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ scenario })
    }).catch(() => {});
  }, [sendWsCommand]);

  const acknowledgeAlert = useCallback((alertId) => {
    sendWsCommand({ action: 'ACK_ALERT', alert_id: alertId });
    fetch(`/api/alerts/${alertId}/ack`, { method: 'POST' }).catch(() => {});
  }, [sendWsCommand]);

  return {
    liveState,
    isConnected,
    activeHorizon,
    setActiveHorizon,
    selectedZoneId,
    setSelectedZoneId,
    activeCamId,
    setActiveCamId,
    camData,
    scenarios,
    setMode,
    setScenario,
    acknowledgeAlert
  };
}
