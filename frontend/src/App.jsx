import React, { useState } from 'react';
import Header from './components/Header';
import VenueMap from './components/VenueMap';
import ActionBanner from './components/ActionBanner';
import CameraDrawer from './components/CameraDrawer';
import AnalyticsModal from './components/AnalyticsModal';
import VideoTestModal from './components/VideoTestModal';
import { useLiveCrowd } from './hooks/useLiveCrowd';

export default function App() {
  const {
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
  } = useLiveCrowd();

  const [isCameraOpen, setIsCameraOpen] = useState(false);
  const [isAnalyticsOpen, setIsAnalyticsOpen] = useState(false);
  const [isVideoTestOpen, setIsVideoTestOpen] = useState(false);
  const [videoTestZoneId, setVideoTestZoneId] = useState('ALL');

  const handleSelectZone = (zoneId) => {
    setSelectedZoneId(zoneId);
    setActiveCamId(zoneId);
    setIsCameraOpen(true);
  };

  const handleOpenZoneCameraFromAlert = (zoneId) => {
    setSelectedZoneId(zoneId);
    setActiveCamId(zoneId);
    setIsCameraOpen(true);
  };

  const handleOpenVideoTest = (zoneId = 'ALL') => {
    setVideoTestZoneId(zoneId);
    setIsVideoTestOpen(true);
  };

  const handleVideoActivated = (zoneId) => {
    setMode('LIVE');
    setSelectedZoneId(zoneId || 'zone_a');
    setActiveCamId(zoneId || 'zone_a');
    setIsCameraOpen(true);
  };

  const activeAlert = (liveState?.active_alerts || []).find(a => !a.acknowledged);
  const selectedZone = (liveState?.zones || []).find(z => z.zone_id === selectedZoneId) || liveState?.zones?.[0];

  return (
    <div className="h-screen w-screen flex flex-col bg-canvas text-slate-100 overflow-hidden select-none">
      {/* Minimal Top Header */}
      <Header
        liveState={liveState}
        isConnected={isConnected}
        onSetMode={setMode}
        onSetScenario={setScenario}
        scenarios={scenarios}
        onOpenAnalytics={() => setIsAnalyticsOpen(true)}
        onOpenVideoTest={() => handleOpenVideoTest('ALL')}
      />

      {/* Live Recording / Simulation Notice Bar */}
      {liveState && (
        <div className={`px-4 py-1 text-center font-mono text-[10px] border-b flex items-center justify-center gap-2 ${
          liveState.is_simulation
            ? 'bg-amber-950/30 border-amber-600/20 text-amber-300'
            : 'bg-emerald-950/30 border-emerald-600/25 text-emerald-300'
        }`}>
          <span className={`w-1.5 h-1.5 rounded-full animate-pulse ${
            liveState.is_simulation ? 'bg-amber-400' : 'bg-emerald-400'
          }`}></span>
          <span className="font-bold">
            {liveState.is_simulation ? 'SIMULATION MODE' : 'LIVE CV PIPELINE'}
          </span>
          <span className="text-slate-400">•</span>
          <span>
            {liveState.is_simulation
              ? `Scenario: ${liveState.scenario_name}`
              : `Analyzing Recording: ${liveState.scenario_name?.replace('LIVE_CV:', '')}`}
          </span>
        </div>
      )}

      {/* Main Single Clean Canvas */}
      <main className="flex-1 p-4 flex flex-col gap-3 overflow-hidden min-h-0 max-w-7xl mx-auto w-full">
        {activeAlert && (
          <ActionBanner
            alert={activeAlert}
            onAcknowledge={acknowledgeAlert}
            onOpenZoneCamera={handleOpenZoneCameraFromAlert}
          />
        )}

        <div className="flex-1 min-h-0">
          <VenueMap
            liveState={liveState}
            activeHorizon={activeHorizon}
            setActiveHorizon={setActiveHorizon}
            selectedZoneId={selectedZoneId}
            onSelectZone={handleSelectZone}
          />
        </div>
      </main>

      {/* Slide-over Camera & Zone Inspector Drawer */}
      <CameraDrawer
        isOpen={isCameraOpen}
        onClose={() => setIsCameraOpen(false)}
        zone={selectedZone}
        camData={camData}
        isSimulation={liveState?.is_simulation}
        onOpenVideoTest={(zid) => handleOpenVideoTest(zid)}
      />

      {/* Video Recording Upload & Accuracy Lab Modal */}
      <VideoTestModal
        isOpen={isVideoTestOpen}
        onClose={() => setIsVideoTestOpen(false)}
        initialZoneId={videoTestZoneId}
        onVideoActivated={handleVideoActivated}
      />

      {/* Analytics & Forensics Modal */}
      <AnalyticsModal
        isOpen={isAnalyticsOpen}
        onClose={() => setIsAnalyticsOpen(false)}
        liveState={liveState}
      />
    </div>
  );
}
