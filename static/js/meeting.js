/**
 * ApexLancer AI - Internal WebRTC Video Meeting Controller
 * Handles 1-on-1 Client <-> Freelancer meetings with camera, microphone, screen sharing, and real-time signaling.
 */

(function() {
    'use strict';

    // State
    let localStream = null;
    let cameraVideoTrack = null;
    let screenTrack = null;
    let isScreenSharing = false;
    let isAudioMuted = false;
    let isVideoOff = false;

    let peerConnection = null;
    let ws = null;
    let iceCandidateQueue = [];
    let isRemoteDescSet = false;

    let meetingTimerInterval = null;
    let meetingSecondsElapsed = 0;

    // Elements
    const localVideo = document.getElementById('local-video');
    const remoteVideo = document.getElementById('remote-video');
    const localPlaceholder = document.getElementById('local-placeholder');
    const remotePlaceholder = document.getElementById('remote-placeholder');
    const remotePlaceholderStatus = document.getElementById('remote-placeholder-status');

    const btnMic = document.getElementById('btn-toggle-mic');
    const btnCam = document.getElementById('btn-toggle-cam');
    const btnScreen = document.getElementById('btn-share-screen');
    const btnLeave = document.getElementById('btn-leave-meeting');
    const btnEndMeeting = document.getElementById('btn-end-meeting');

    const statusPill = document.getElementById('meeting-status-pill');
    const statusText = document.getElementById('meeting-status-text');
    const timerDisplay = document.getElementById('meeting-timer');
    const alertBanner = document.getElementById('meeting-alert-banner');
    const alertText = document.getElementById('meeting-alert-text');

    const localMicBadge = document.getElementById('local-mic-badge');
    const remoteMicBadge = document.getElementById('remote-mic-badge');

    // Retrieve config passed from Django template
    const configEl = document.getElementById('meeting-config');
    if (!configEl) {
        console.error('Meeting configuration element not found.');
        return;
    }

    const meetingId = configEl.dataset.meetingId;
    const meetingCode = configEl.dataset.meetingCode;
    const chatReturnUrl = configEl.dataset.chatReturnUrl || '/';
    const isHost = configEl.dataset.isHost === 'true';
    
    let iceServers = [{ urls: 'stun:stun.l.google.com:19302' }];
    try {
        iceServers = JSON.parse(configEl.dataset.iceServers || '[]');
        if (!iceServers.length) {
            iceServers = [{ urls: 'stun:stun.l.google.com:19302' }];
        }
    } catch (e) {
        console.warn('Using default fallback STUN servers:', e);
    }

    let currentUser = { id: 0, username: 'User' };
    try {
        currentUser = JSON.parse(configEl.dataset.currentUser || '{}');
    } catch (e) {}

    // -------------------------------------------------------------
    // 1. Initialization
    // -------------------------------------------------------------
    async function init() {
        startTimer();
        bindUIEvents();
        await setupLocalMedia();
        initWebSocket();
    }

    function showAlert(msg) {
        if (!alertBanner || !alertText) return;
        alertText.innerText = msg;
        alertBanner.classList.remove('hidden');
    }

    function hideAlert() {
        if (!alertBanner) return;
        alertBanner.classList.add('hidden');
    }

    function setStatus(text, type = 'waiting') {
        if (!statusPill || !statusText) return;
        statusText.innerText = text;
        statusPill.className = `meeting-status-pill status-${type}`;
    }

    // -------------------------------------------------------------
    // 2. Camera & Microphone Setup
    // -------------------------------------------------------------
    async function setupLocalMedia() {
        try {
            // Attempt video + audio
            localStream = await navigator.mediaDevices.getUserMedia({
                video: {
                    width: { ideal: 1280 },
                    height: { ideal: 720 },
                    facingMode: 'user'
                },
                audio: {
                    echoCancellation: true,
                    noiseSuppression: true
                }
            });
            localVideo.srcObject = localStream;
            localPlaceholder.classList.add('hidden');
            
            const vTracks = localStream.getVideoTracks();
            if (vTracks.length > 0) {
                cameraVideoTrack = vTracks[0];
            }
        } catch (err) {
            console.warn('Could not get webcam video. Attempting audio-only mode...', err);
            try {
                // Fallback to audio only
                localStream = await navigator.mediaDevices.getUserMedia({ audio: true });
                localVideo.srcObject = localStream;
                isVideoOff = true;
                btnCam.classList.add('off');
                btnCam.innerHTML = '<i class="bi bi-camera-video-off-fill"></i>';
                localPlaceholder.classList.remove('hidden');
                showAlert('Webcam is unavailable or denied. Connected in audio-only mode.');
            } catch (audioErr) {
                console.error('Microphone and camera permissions denied:', audioErr);
                showAlert('Microphone and camera permissions are required to speak and see peers.');
                // Empty stream placeholder
                localStream = new MediaStream();
                localVideo.srcObject = localStream;
            }
        }
    }

    // -------------------------------------------------------------
    // 3. WebSockets Signaling
    // -------------------------------------------------------------
    function initWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws/meeting/${meetingId}/`;

        setStatus('Connecting to room...', 'waiting');
        ws = new WebSocket(wsUrl);

        ws.onopen = function() {
            setStatus('Waiting for other participant...', 'waiting');
            // Send ready state to inform server and room
            ws.send(JSON.stringify({ type: 'ready' }));
        };

        ws.onmessage = async function(e) {
            try {
                const data = JSON.parse(e.data);
                handleSignalingMessage(data);
            } catch (err) {
                console.error('Error handling signaling message:', err);
            }
        };

        ws.onclose = function(e) {
            console.log('Meeting WebSocket closed code:', e.code);
            if (e.code === 4003) {
                alert('Access Denied: You are not authorized to join this meeting.');
                window.location.href = chatReturnUrl;
            } else if (e.code === 4005) {
                alert('This meeting has ended or was cancelled.');
                window.location.href = chatReturnUrl;
            } else {
                setStatus('Disconnected', 'disconnected');
            }
        };

        ws.onerror = function(err) {
            console.error('WebSocket signaling error:', err);
        };
    }

    // -------------------------------------------------------------
    // 4. WebRTC Peer Connection & Signaling Handlers
    // -------------------------------------------------------------
    function createPeerConnection() {
        if (peerConnection) return peerConnection;

        peerConnection = new RTCPeerConnection({ iceServers: iceServers });
        isRemoteDescSet = false;
        iceCandidateQueue = [];

        // Add local tracks
        if (localStream) {
            localStream.getTracks().forEach(track => {
                peerConnection.addTrack(track, localStream);
            });
        }

        // Handle remote tracks
        peerConnection.ontrack = function(event) {
            const [remoteStream] = event.streams;
            remoteVideo.srcObject = remoteStream;
            remotePlaceholder.classList.add('hidden');
            setStatus('Connected', 'connected');
            hideAlert();
        };

        // Send ICE candidate
        peerConnection.onicecandidate = function(event) {
            if (event.candidate && ws && ws.readyState === WebSocket.OPEN) {
                ws.send(JSON.stringify({
                    type: 'ice_candidate',
                    candidate: event.candidate
                }));
            }
        };

        peerConnection.onconnectionstatechange = function() {
            const state = peerConnection.connectionState;
            console.log('RTCPeerConnection state:', state);
            if (state === 'connected') {
                setStatus('Connected', 'connected');
            } else if (state === 'disconnected') {
                setStatus('Participant disconnected', 'waiting');
            } else if (state === 'failed') {
                setStatus('Connection failed', 'disconnected');
            }
        };

        return peerConnection;
    }

    async function handleSignalingMessage(data) {
        const type = data.type;

        switch(type) {
            case 'user_joined':
                if (!data.is_self) {
                    setStatus('Peer joined. Connecting...', 'waiting');
                    if (remotePlaceholderStatus) {
                        remotePlaceholderStatus.innerText = 'Connecting media stream...';
                    }
                    // Current peer initiates offer to the newcomer
                    createPeerConnection();
                    await createAndSendOffer();
                }
                break;

            case 'ready':
                // Other peer is ready; can initiate offer
                createPeerConnection();
                await createAndSendOffer();
                break;

            case 'offer':
                createPeerConnection();
                await peerConnection.setRemoteDescription(new RTCSessionDescription(data.offer));
                isRemoteDescSet = true;
                await processBufferedIceCandidates();

                const answer = await peerConnection.createAnswer();
                await peerConnection.setLocalDescription(answer);

                ws.send(JSON.stringify({
                    type: 'answer',
                    answer: answer
                }));

                // Sync current media state with peer
                sendMediaState();
                break;

            case 'answer':
                if (peerConnection) {
                    await peerConnection.setRemoteDescription(new RTCSessionDescription(data.answer));
                    isRemoteDescSet = true;
                    await processBufferedIceCandidates();
                }
                break;

            case 'ice_candidate':
                if (data.candidate) {
                    const candidate = new RTCIceCandidate(data.candidate);
                    if (isRemoteDescSet && peerConnection) {
                        try {
                            await peerConnection.addIceCandidate(candidate);
                        } catch (e) {
                            console.error('Error adding ICE candidate:', e);
                        }
                    } else {
                        iceCandidateQueue.push(candidate);
                    }
                }
                break;

            case 'media_state':
                // Update remote user UI indicators
                if (remoteMicBadge) {
                    remoteMicBadge.classList.toggle('muted', data.is_audio_muted);
                    remoteMicBadge.innerHTML = data.is_audio_muted ? '<i class="bi bi-mic-mute-fill"></i>' : '<i class="bi bi-mic-fill"></i>';
                }
                if (data.is_video_off) {
                    remotePlaceholder.classList.remove('hidden');
                    if (remotePlaceholderStatus) remotePlaceholderStatus.innerText = 'Camera is turned off';
                } else {
                    if (remoteVideo.srcObject) remotePlaceholder.classList.add('hidden');
                }
                break;

            case 'user_left':
                // Reset remote video state
                if (remoteVideo) remoteVideo.srcObject = null;
                remotePlaceholder.classList.remove('hidden');
                if (remotePlaceholderStatus) {
                    remotePlaceholderStatus.innerText = 'Participant has left the room.';
                }
                setStatus('Participant left', 'waiting');
                if (peerConnection) {
                    peerConnection.close();
                    peerConnection = null;
                }
                break;

            case 'meeting_ended':
                alert('This meeting has officially ended.');
                cleanupAndExit();
                break;
        }
    }

    async function createAndSendOffer() {
        try {
            const offer = await peerConnection.createOffer({
                offerToReceiveAudio: true,
                offerToReceiveVideo: true
            });
            await peerConnection.setLocalDescription(offer);

            ws.send(JSON.stringify({
                type: 'offer',
                offer: offer
            }));
        } catch (e) {
            console.error('Failed to create offer:', e);
        }
    }

    async function processBufferedIceCandidates() {
        while (iceCandidateQueue.length > 0) {
            const candidate = iceCandidateQueue.shift();
            try {
                await peerConnection.addIceCandidate(candidate);
            } catch (e) {
                console.error('Error adding buffered ICE candidate:', e);
            }
        }
    }

    function sendMediaState() {
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({
                type: 'media_state',
                is_audio_muted: isAudioMuted,
                is_video_off: isVideoOff,
                is_screen_sharing: isScreenSharing
            }));
        }
    }

    // -------------------------------------------------------------
    // 5. User Controls (Mute, Camera, Screen Share, Leave)
    // -------------------------------------------------------------
    function bindUIEvents() {
        // Toggle Microphone
        if (btnMic) {
            btnMic.addEventListener('click', () => {
                if (!localStream) return;
                const audioTracks = localStream.getAudioTracks();
                if (audioTracks.length === 0) return;

                isAudioMuted = !isAudioMuted;
                audioTracks.forEach(t => t.enabled = !isAudioMuted);

                btnMic.classList.toggle('muted', isAudioMuted);
                btnMic.innerHTML = isAudioMuted ? '<i class="bi bi-mic-mute-fill"></i>' : '<i class="bi bi-mic-fill"></i>';

                if (localMicBadge) {
                    localMicBadge.classList.toggle('muted', isAudioMuted);
                    localMicBadge.innerHTML = isAudioMuted ? '<i class="bi bi-mic-mute-fill"></i>' : '<i class="bi bi-mic-fill"></i>';
                }

                sendMediaState();
            });
        }

        // Toggle Camera
        if (btnCam) {
            btnCam.addEventListener('click', () => {
                if (!localStream) return;
                const videoTracks = localStream.getVideoTracks();
                if (videoTracks.length === 0) return;

                isVideoOff = !isVideoOff;
                videoTracks.forEach(t => t.enabled = !isVideoOff);

                btnCam.classList.toggle('off', isVideoOff);
                btnCam.innerHTML = isVideoOff ? '<i class="bi bi-camera-video-off-fill"></i>' : '<i class="bi bi-camera-video-fill"></i>';
                localPlaceholder.classList.toggle('hidden', !isVideoOff);

                sendMediaState();
            });
        }

        // Screen Sharing
        if (btnScreen) {
            btnScreen.addEventListener('click', toggleScreenShare);
        }

        // Leave Meeting
        if (btnLeave) {
            btnLeave.addEventListener('click', () => {
                if (confirm('Are you sure you want to leave this meeting?')) {
                    cleanupAndExit();
                }
            });
        }

        // End Meeting (Host only)
        if (btnEndMeeting) {
            btnEndMeeting.addEventListener('click', async () => {
                if (confirm('End meeting for everyone? This will conclude the meeting.')) {
                    try {
                        const csrftoken = getCookie('csrftoken');
                        await fetch(`/meetings/${meetingId}/end/`, {
                            method: 'POST',
                            headers: {
                                'X-CSRFToken': csrftoken,
                                'X-Requested-With': 'XMLHttpRequest'
                            }
                        });
                    } catch (e) {
                        console.error('End meeting request failed:', e);
                    }
                    cleanupAndExit();
                }
            });
        }
    }

    async function toggleScreenShare() {
        if (!isScreenSharing) {
            try {
                const screenStream = await navigator.mediaDevices.getDisplayMedia({ video: true, audio: false });
                screenTrack = screenStream.getVideoTracks()[0];

                // When user clicks the browser native "Stop sharing" button
                screenTrack.onended = () => {
                    stopScreenShare();
                };

                // Replace outgoing video track on peer connection
                if (peerConnection) {
                    const senders = peerConnection.getSenders();
                    const videoSender = senders.find(s => s.track && s.track.kind === 'video');
                    if (videoSender) {
                        await videoSender.replaceTrack(screenTrack);
                    }
                }

                // Show screen locally
                localVideo.srcObject = screenStream;
                localVideo.closest('.video-card').classList.add('screen-sharing');
                isScreenSharing = true;

                btnScreen.classList.add('active');
                btnScreen.innerHTML = '<i class="bi bi-stop-circle-fill"></i> <span class="d-none d-md-inline">Stop Sharing</span>';

                sendMediaState();
            } catch (err) {
                console.warn('Screen share cancelled or denied:', err);
            }
        } else {
            stopScreenShare();
        }
    }

    async function stopScreenShare() {
        if (!isScreenSharing) return;

        if (screenTrack) {
            screenTrack.stop();
            screenTrack = null;
        }

        // Restore camera video track
        if (peerConnection && cameraVideoTrack) {
            const senders = peerConnection.getSenders();
            const videoSender = senders.find(s => s.track && s.track.kind === 'video');
            if (videoSender) {
                await videoSender.replaceTrack(cameraVideoTrack);
            }
        }

        localVideo.srcObject = localStream;
        localVideo.closest('.video-card').classList.remove('screen-sharing');
        isScreenSharing = false;

        btnScreen.classList.remove('active');
        btnScreen.innerHTML = '<i class="bi bi-display"></i> <span class="d-none d-md-inline">Share Screen</span>';

        sendMediaState();
    }

    function cleanupAndExit() {
        // Stop local tracks
        if (localStream) {
            localStream.getTracks().forEach(track => track.stop());
        }
        if (screenTrack) {
            screenTrack.stop();
        }

        // Close WebRTC
        if (peerConnection) {
            peerConnection.close();
            peerConnection = null;
        }

        // Notify server and close WS
        if (ws && ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: 'leave' }));
            ws.close();
        }

        clearInterval(meetingTimerInterval);

        // Redirect back to chat
        window.location.href = chatReturnUrl;
    }

    // -------------------------------------------------------------
    // 6. Elapsed Time Timer
    // -------------------------------------------------------------
    function startTimer() {
        meetingSecondsElapsed = 0;
        meetingTimerInterval = setInterval(() => {
            meetingSecondsElapsed++;
            const hrs = Math.floor(meetingSecondsElapsed / 3600);
            const mins = Math.floor((meetingSecondsElapsed % 3600) / 60);
            const secs = meetingSecondsElapsed % 60;

            const formatted = (hrs > 0 ? String(hrs).padStart(2, '0') + ':' : '') +
                              String(mins).padStart(2, '0') + ':' +
                              String(secs).padStart(2, '0');

            if (timerDisplay) timerDisplay.innerText = formatted;
        }, 1000);
    }

    function getCookie(name) {
        let cookieValue = null;
        if (document.cookie && document.cookie !== '') {
            const cookies = document.cookie.split(';');
            for (let i = 0; i < cookies.length; i++) {
                const cookie = cookies[i].trim();
                if (cookie.substring(0, name.length + 1) === (name + '=')) {
                    cookieValue = decodeURIComponent(cookie.substring(name.length + 1));
                    break;
                }
            }
        }
        return cookieValue;
    }

    // Start on DOM ready
    document.addEventListener('DOMContentLoaded', init);

})();
