(function () {
    
    
    function getQueryParams() {
        const params = new URLSearchParams(window.location.search);
        return {
          videoUrl: params.get("video_url"),        // video1/stream.mpd
          scenarioId: params.get("scenario_id"),
          videoId: params.get("video_id")
        };
      }
      
    const { videoUrl, scenarioId, videoId } = getQueryParams();
    const fullUrl = location.origin + "/" + videoUrl;  // http://10.0.0.2/video1/stream.mpd
    var player = dashjs.MediaPlayer().create();
    var video = document.querySelector("#videoPlayer");
      

    player.updateSettings({
        streaming: {
            abr: {
                rules: {
                    throughputRule: {
                        active: true
                    } ,
                    bolaRule: {
                        active: false 
                    },
                    insufficientBufferRule: {
                        active: true
                    },
                    switchHistoryRule: {
                        active: false
                    },
                    droppedFramesRule: {
                        active: false
                    },
                    abandonRequestsRule: {
                        active: false
                    }
                }
            }
        }
    });

    
    
    player.initialize(video, fullUrl, false);

    window.isFinalPlaybackEnded = false;

    var startupStartTime = null;

    var ituSegments = [];  // Pour stocker les segments format ITU


    var reelTimeMetrics = {
        bufferLevel: [],
        bitrate: [],
        resolution: [],
        calculatedBitrate: []
    };


    function buildITUJson(finalMetrics, streamId) {
        return {
          I11: {
            segments: [],  // vide en Mode 0
            streamId: streamId
          },
          I13: {
            segments: ituSegments.map(s => ({
              start: Number(s.start),
              duration: Number(s.duration),
              bitrate: Number(s.bitrate),
              fps: s.fps,
              resolution: s.resolution,
              codec: s.codec
            })),
            streamId: streamId
          },
          I23: {
            stalling: stalls.map(([start, dur]) => [Number(start), Number(dur)]),
            streamId: streamId
          },
          IGen: {
            device: navigator.platform || "pc",
            displaySize: `${screen.width}x${screen.height}`,
            viewingDistance: "150cm"
          }
        };
      }
      

    var finalMetrics = {};
    let firstVideoFragmentReceived = false;

// ➤ Démarre le chrono dès que le MPD est chargé
player.on(dashjs.MediaPlayer.events.MANIFEST_LOADED, function () {
    startupStartTime = performance.now();
    firstVideoFragmentReceived = false;
    console.log("⏱️ Startup timer started at MANIFEST_LOADED");
});

// ➤ Stoppe le chrono dès que le premier segment vidéo est reçu
player.on(dashjs.MediaPlayer.events.FRAGMENT_LOADING_COMPLETED, function (e) {
    if (!firstVideoFragmentReceived && e.request?.mediaType === "video") {
        const startupTime = performance.now() - startupStartTime;
        document.getElementById('startup').innerText = startupTime.toFixed(0);
        console.log("✅ Startup delay mesuré (manifest ➜ fragment) :", startupTime.toFixed(0), "ms");
        firstVideoFragmentReceived = true;
    }
});


    var eventPoller = setInterval(function () {
        var streamInfo = player.getActiveStream()?.getStreamInfo();
        var dashMetrics = player.getDashMetrics();
        var dashAdapter = player.getDashAdapter();
        
        if (dashMetrics && streamInfo) {
            const periodIdx = streamInfo.index;
            var repSwitch = dashMetrics.getCurrentRepresentationSwitch('video', true);
            var bufferLevel = dashMetrics.getCurrentBufferLevel('video', true);
            var bitrate = repSwitch ? Math.round(dashAdapter.getBandwidthForRepresentation(repSwitch.to, periodIdx) / 1000) : "N/A";
            
            var adaptation = dashAdapter.getAdaptationForType(periodIdx, 'video', streamInfo);
            var currentRep = adaptation?.Representation_asArray?.find(rep => rep.id === repSwitch?.to);
            
            var rawFrameRate = currentRep?.frameRate || "N/A";
            var frameRate = "N/A";
            if (rawFrameRate !== "N/A") {
            frameRate = parseInt(rawFrameRate.split('/')[0], 10);
            }

            var resolution = currentRep ? `${currentRep.width}x${currentRep.height}` : "N/A";

            reelTimeMetrics.bufferLevel.push(bufferLevel);
            reelTimeMetrics.bitrate.push(bitrate);
            reelTimeMetrics.resolution.push(resolution);
            reelTimeMetrics.calculatedBitrate.push(document.getElementById('calculatedBitrate')?.innerText || "N/A");
            ituSegments.push({
                start:      video.currentTime,
                duration:   1.0,
                bitrate:    bitrate,
                codec:      "h264",
                fps:        frameRate,
                resolution: resolution
            });


            document.getElementById('bufferLevel').innerText = bufferLevel ? bufferLevel.toFixed(2) : "N/A";
            document.getElementById('reportedBitrate').innerText = bitrate;
            document.getElementById('resolution').innerText = resolution;
            document.getElementById('framerate').innerText = frameRate;

            
        }
    }, 1000);
    var totalPlaybackTime = 0;   
    var totalRebufferTime = 0;   
    var lastStateChangeTime = performance.now()
    var currentState = null;     

    
player.on(dashjs.MediaPlayer.events.PLAYBACK_STARTED, function () {
    currentState = "playing";
    lastStateChangeTime = performance.now();
    console.log("PLAYBACK_STARTED à " + lastStateChangeTime + " ms");
});


player.on(dashjs.MediaPlayer.events.BUFFER_EMPTY, function () {
    if (currentState === "playing") {
        var now = performance.now();
        totalPlaybackTime += now - lastStateChangeTime;
        lastStateChangeTime = now;
        currentState = "buffering";
        console.log("BUFFER_EMPTY à " + now + " ms – passage en état 'buffering'");
    }
});

player.on(dashjs.MediaPlayer.events.BUFFER_LOADED, function () {
    if (currentState === "buffering") {
        var now = performance.now();
        totalRebufferTime += now - lastStateChangeTime;
        lastStateChangeTime = now;
        currentState = "playing";
        console.log("BUFFER_LOADED à " + now + " ms – reprise en état 'playing'");
    }
});


player.on(dashjs.MediaPlayer.events.PLAYBACK_PAUSED, function () {
    if (currentState === "playing") {
        var now = performance.now();
        totalPlaybackTime += now - lastStateChangeTime;
    }
    currentState = "paused";
    console.log("PLAYBACK_PAUSED à " + performance.now() + " ms");
});


video.addEventListener("playing", function () {
    if (currentState === "paused") {
        currentState = "playing";
        lastStateChangeTime = performance.now();
        console.log("Reprise de lecture ('playing') à " + lastStateChangeTime + " ms");
    }
});


player.on(dashjs.MediaPlayer.events.PLAYBACK_ENDED, function () {
    var now = performance.now();
    if (currentState === "playing") {
        totalPlaybackTime += now - lastStateChangeTime;
    } else if (currentState === "buffering") {
        totalRebufferTime += now - lastStateChangeTime;
    }
    var totalDuration = totalPlaybackTime + totalRebufferTime;
    var rebufferRatio = totalDuration > 0 ? (totalRebufferTime / totalDuration) * 100 : 0;
    document.getElementById('rebufferRatio').innerText = rebufferRatio.toFixed(2);
    console.log("PLAYBACK_ENDED – Temps de lecture : " + totalPlaybackTime.toFixed(0) + " ms, Temps de re‑buffering : " + totalRebufferTime.toFixed(0) + " ms, Ratio : " + rebufferRatio.toFixed(2) + "%");

    clearInterval(eventPoller);
    clearInterval(bitrateCalculator);
});


function saveJSON(dataObj, filename) {
    const blob = new Blob([JSON.stringify(dataObj, null, 2)], { type: "application/json;charset=utf-8;" });
    const link = document.createElement("a");
    link.setAttribute("href", URL.createObjectURL(blob));
    link.setAttribute("download", filename);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  }

var firstVideoChunkDelivered = false;
    var videoStartFailureTimeout = null;
    var cutoffTime = 10000; 

    player.on(dashjs.MediaPlayer.events.PLAYBACK_STARTED, function () {
        videoStartFailureTimeout = setTimeout(function () {
            if (!firstVideoChunkDelivered) {
                document.getElementById('videoStartFailure').innerText = "Yes";
                console.log("Video Start Failure – Premier segment non reçu en moins de 10 secondes");
            }
        }, cutoffTime);
    });

    // Dès que le premier fragment vidéo est entièrement chargé, on annule le timer
    player.on(dashjs.MediaPlayer.events.FRAGMENT_LOADING_COMPLETED, function (e) {
        if (e.request && e.request.mediaType === "video" && !firstVideoChunkDelivered) {
            firstVideoChunkDelivered = true;
            if (videoStartFailureTimeout) {
                clearTimeout(videoStartFailureTimeout);
            }
            document.getElementById('videoStartFailure').innerText = "No";
            console.log("Premier fragment vidéo reçu – Pas de Video Start Failure");
        }
    });


    var wabTracker = {
        currentQualityIndex: null, // indice de la qualité actuellement affichée
        qualityStartTimeMs: 0,       // heure de début de cette qualité (ms)
        sumBitrateTime: 0,           // somme cumulée de (bitrate * temps joué) en bits
        totalPlayTime: 0             // temps total joué en secondes
    };

    
    function getBitrateForQualityIndex(qualityIndex) {
        var bitrateInfoList = player.getBitrateInfoListFor("video");
        if (bitrateInfoList && bitrateInfoList[qualityIndex]) {
            return bitrateInfoList[qualityIndex].bitrate;
        }
        return 0;
    }

  
    function updateWAB() {
        var wabElement = document.getElementById("weightedAverage");
        if (wabTracker.totalPlayTime > 0) {
            // Calcul en bits/sec puis conversion en Kbps pour affichage
            var wabBps = wabTracker.sumBitrateTime / wabTracker.totalPlayTime;
            var wabKbps = wabBps / 1000;
            wabElement.innerText = wabKbps.toFixed(0);
        } else {
            wabElement.innerText = "-";
        }
    }


    player.on(dashjs.MediaPlayer.events.QUALITY_CHANGE_RENDERED, function(e) {
        var now = performance.now();
        if (wabTracker.currentQualityIndex !== null) {
            var elapsedMs = now - wabTracker.qualityStartTimeMs;
            var elapsedSec = elapsedMs / 1000;
            var oldBitrate = getBitrateForQualityIndex(wabTracker.currentQualityIndex);
            wabTracker.sumBitrateTime += oldBitrate * elapsedSec;
            wabTracker.totalPlayTime += elapsedSec;
        }
      
        wabTracker.currentQualityIndex = e.newQuality;
        wabTracker.qualityStartTimeMs = now;
        updateWAB();
    });

    player.on(dashjs.MediaPlayer.events.PLAYBACK_ENDED, function() {
        var now = performance.now();
        if (wabTracker.currentQualityIndex !== null) {
            var elapsedSec = (now - wabTracker.qualityStartTimeMs) / 1000;
            var oldBitrate = getBitrateForQualityIndex(wabTracker.currentQualityIndex);
            wabTracker.sumBitrateTime += oldBitrate * elapsedSec;
            wabTracker.totalPlayTime += elapsedSec;
        }
        updateWAB();
    });




var qualitySwitchCount = 0;

player.on(dashjs.MediaPlayer.events.QUALITY_CHANGE_RENDERED, function(e) {
var now = performance.now();

if (wabTracker.currentQualityIndex !== null) {
    // Clôture du segment précédent pour le calcul du WAB
    var elapsedMs = now - wabTracker.qualityStartTimeMs;
    var elapsedSec = elapsedMs / 1000;
    var oldBitrate = getBitrateForQualityIndex(wabTracker.currentQualityIndex);
    wabTracker.sumBitrateTime += oldBitrate * elapsedSec;
    wabTracker.totalPlayTime += elapsedSec;
    qualitySwitchCount++;
    document.getElementById("qualitySwitchCount").innerText = qualitySwitchCount;
    console.log("Quality switch detected. Total quality switches: " + qualitySwitchCount);
}
// Mise à jour du quality index et de l'heure de début pour la nouvelle qualité
wabTracker.currentQualityIndex = e.newQuality;
wabTracker.qualityStartTimeMs = now;
updateWAB();
});

player.on(dashjs.MediaPlayer.events.PLAYBACK_ENDED, function() {
var now = performance.now();
if (wabTracker.currentQualityIndex !== null) {
    var elapsedSec = (now - wabTracker.qualityStartTimeMs) / 1000;
    var oldBitrate = getBitrateForQualityIndex(wabTracker.currentQualityIndex);
    wabTracker.sumBitrateTime += oldBitrate * elapsedSec;
    wabTracker.totalPlayTime += elapsedSec;
}
updateWAB();
});


var stallCount = 0;
var isStalling = false; // Flag pour éviter le double comptage
var stallStartPerf = null;
var stallStartVideoTime = null;
var stalls = []; 

// Variables globales à avoir en haut de ton IIFE
var stallCount = 0;
var isStalling = false;
var stallStartPerf = null;
var stallStartVideoTime = null;
var stalls = [];        // [[startSec, durationSec], …]
 // ituSegments est déjà déclaré plus haut

// Lorsqu'on détecte un stall via BUFFER_EMPTY
player.on(dashjs.MediaPlayer.events.BUFFER_EMPTY, function() {
    if (!isStalling) {
        // 1) incrémente et UI
        stallCount++;
        document.getElementById('stallCount').innerText = stallCount;
        console.log("Stall detected via BUFFER_EMPTY. Total stalls: " + stallCount);

        // 2) démarre le comptage
        isStalling = true;
        stallStartPerf      = performance.now();
        stallStartVideoTime = video.currentTime;
    }
});

// Lorsqu'on détecte un stall via PLAYBACK_STALLED
player.on(dashjs.MediaPlayer.events.PLAYBACK_STALLED, function() {
    if (!isStalling) {
        stallCount++;
        document.getElementById('stallCount').innerText = stallCount;
        console.log("Stall detected via PLAYBACK_STALLED. Total stalls: " + stallCount);

        isStalling = true;
        stallStartPerf      = performance.now();
        stallStartVideoTime = video.currentTime;
    }
});

// Réinitialisation du flag et collecte de la durée
function finishStall(viaEvent) {
    if (isStalling) {
        var nowPerf     = performance.now();
        var durationSec = (nowPerf - stallStartPerf) / 1000;

        // stocke dans stalls
        stalls.push([ stallStartVideoTime, durationSec ]);

        // stocke aussi dans ituSegments au format ITU
        ituSegments.push({
            start:    stallStartVideoTime,
            duration: durationSec,
            // tu peux ajouter bitrate, codec, fps, etc. ici si besoin
        });

        console.log(
          `Stall #${stallCount} ended via ${viaEvent}: ` +
          `start=${stallStartVideoTime.toFixed(2)}s, ` +
          `duration=${durationSec.toFixed(2)}s`
        );

        // reset
        isStalling = false;
        stallStartPerf = stallStartVideoTime = null;
    }
}

// Réinitialisation du flag lorsque le buffer est rechargé ou la lecture démarre
player.on(dashjs.MediaPlayer.events.BUFFER_LOADED,    () => finishStall('BUFFER_LOADED'));
player.on(dashjs.MediaPlayer.events.PLAYBACK_STARTED, () => finishStall('PLAYBACK_STARTED'));
video.addEventListener('playing',                      () => finishStall('video.playing'));


    if (video.webkitVideoDecodedByteCount !== undefined) {
        var lastDecodedByteCount = 0;
        const bitrateInterval = 5;
        var bitrateCalculator = setInterval(function () {
            var calculatedBitrate = (((video.webkitVideoDecodedByteCount - lastDecodedByteCount) / 1000) * 8) / bitrateInterval;
            document.getElementById('calculatedBitrate').innerText = Math.round(calculatedBitrate) + " Kbps";
            lastDecodedByteCount = video.webkitVideoDecodedByteCount;
        }, bitrateInterval * 1000);
    } else {
        document.getElementById('chrome-only').style.display = "none";
    }


    video.addEventListener("ended", function () {
        if (!window.isFinalPlaybackEnded) {
            window.isFinalPlaybackEnded = true;
            console.log("📦 La vidéo est terminée – envoi des métriques");
    
            let finalMetrics = {
                bufferLevel: document.getElementById('bufferLevel')?.innerText.trim() || "N/A",
                reportedBitrate: document.getElementById('reportedBitrate')?.innerText.trim() || "N/A",
                resolution: document.getElementById('resolution')?.innerText.trim() || "N/A",
                frameRate: document.getElementById('framerate')?.innerText.trim() || "N/A",
                startupTime: document.getElementById('startup')?.innerText.trim() || "N/A",
                rebufferRatio: (totalPlaybackTime + totalRebufferTime) > 0 ?
                ((totalRebufferTime / (totalPlaybackTime + totalRebufferTime)) * 100).toFixed(2) : "0.00",
                videoStartFailure: document.getElementById('videoStartFailure')?.innerText.trim() || "N/A",
                weightedAverageBitrate: document.getElementById('weightedAverage')?.innerText.trim() || "N/A",
                stallCount: document.getElementById('stallCount')?.innerText.trim() || "N/A",
                qualitySwitchCount: document.getElementById('qualitySwitchCount')?.innerText.trim() || "N/A",
                calculatedBitrate: document.getElementById('calculatedBitrate')?.innerText.trim() || "N/A",
                stalls: stalls.slice()  // très important pour ITU
            };
    
            let fullMetrics = {
                reel_time_metrics: reelTimeMetrics,
                final_metrics: finalMetrics
            };
    
            let ituJson = buildITUJson(fullMetrics, player.getActiveStream()?.getStreamInfo()?.id || 42);
    
            let unifiedJSON = {
                scenario_id: scenarioId,
                video_id: videoId,
                videoMetrics: fullMetrics,
                videoMetrics_ITU: ituJson
            };
    
            let filename = `videoMetrics_scenario_${scenarioId}_${videoId}.json`;

            saveJSON(unifiedJSON, filename);

    
            console.log("✅ Métriques sauvegardées dans videoMetrics_combined.json");
    
            clearInterval(eventPoller);
            clearInterval(bitrateCalculator);
        }
    });
})(); 




