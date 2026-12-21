FAQ:

Q: - When I turn the volume down on the Monitor mix slider, the volume in the headphones also goes down. Is that intentional? can I have the monitors off and still get volume in the headphones?

A: - Yes, that is completely intentional—because "Monitor Mix" on the EVO 4 is not a volume knob for studio monitor speakers.

What "Monitor Mix" Actually Controls

In audio recording, "monitoring" means listening to your own voice or instrument while you record. The Monitor Mix slider is a crossfader (balance blend) between two audio sources feeding both your headphones and speaker outputs:
• 0% (All the way left — Direct Input): You hear 100% live microphone/instrument input (zero latency) and 0% computer/DAW playback. If nothing is plugged into Mic 1 or Mic 2—or you aren't speaking into the mic—sliding this toward 0% makes your computer audio disappear completely!
• 50% (Center): You hear an equal 50/50 blend of your live microphones and your computer playback.
• 100% (All the way right — DAW / Computer Playback): You hear 100% computer audio (YouTube, Spotify, DAW tracks) and 0% direct mic monitoring.

How to Set It Up When You Only Use Headphones

• If you are just listening to computer audio (music, videos, mixing): Leave Monitor Mix at 100% and use Main Volume to control how loud your headphones are.
• If you are recording vocals or instruments and want to hear yourself: Set Monitor Mix around 50% (or blend to taste) so you hear both your mic and your backing track in your headphones.
• Speaker Outputs vs. Headphones: On the EVO 4 hardware, the headphone jack and rear speaker outputs share the exact same Main Volume circuit—when you plug headphones into the front jack, the EVO 4 automatically mutes the rear speaker outputs for you.

Q: - How does the loopback mix work?

A: - Loopback is an internal virtual audio mixer built right into your EVO 4 hardware chip. It takes audio that is playing out of your computer (like YouTube, Spotify, a game, or a Zoom guest) and routes it back into your computer as a virtual microphone input (Channels 3 & 4) so you can record or stream it alongside your real microphones.

How the Signal Flow Works

When you look at EVO4: USB Audio in Linux, it exposes 4 input channels:
• Channels 1 & 2: Your physical Mic/Line 1 and Mic/Line 2 jacks.
• Channels 3 & 4 (Loopback): The stereo output of your GUI's Loopback Mixer column.
Whenever you adjust the three sliders in your Loopback Mixer column, you are mixing a custom feed exclusively for Channels 3 & 4—without changing what you hear in your own headphones:
• Mic 1 Send: Controls how loud Mic 1 is inside the Loopback stream.
• Mic 2 Send: Controls how loud Mic 2 is inside the Loopback stream.
• PC Audio: Controls how loud your computer's playback audio (OUT 1+2) is inside the Loopback stream.

Common Real-World Uses

1. Streaming or Podcasting (OBS, Discord, Zoom):
	• Turn PC Audio up to 0 dB and Mic 1 Send up to 0 dB.
	• In OBS or your recording software, select EVO 4 Channels 3+4 (Loopback) as your single mic source—your viewers will hear both your voice and your computer's music/game audio blended cleanly together.
2. Sampling Audio from a Browser or Video:
	• Set Mic 1 & 2 Send to Off (-60) and PC Audio to 0 dB.
	• Record Channels 3 & 4 in Audacity, Ardour, or Reaper to capture crystal-clear system audio with zero room noise or cable loss.

One Important Tip: Avoid Feedback Loops!

• Never enable "Live Monitoring" / "Listen to this device" on Channels 3 & 4 inside your recording app while PC Audio is turned up in the Loopback Mixer—otherwise your computer audio will loop back into itself infinitely and create a loud screech.
• Also note: Because the EVO 4's internal mixer chip is write-only over USB, when you first open your GUI, the Loopback sliders display their default positions until you move them or click Load Preset to push your saved loopback mix to the hardware.

Q: - 
What might be a good setting to record MIC1 and the PC in a recording app?

A: - Set your recording app to capture Channels 3 & 4 (Loopback) of the EVO 4, and balance the levels so your voice sits clearly above the computer audio.
Because the Loopback Mixer combines your mic and PC audio into a single stereo feed before it reaches your recording app, setting the balance properly up front makes your recording sound clean without having to fix it later.

1. Recommended Settings in Your EVO 4 GUI


Control	Recommended Setting	Why
Mic 1 Gain	Aim for -12 dB to -6 dB peaks on the Mic 1 meter	Gives a strong, clear vocal signal with plenty of headroom so loud laughs or emphasis don't clip into the red.
+48V Phantom	On (condenser mic) or Off (dynamic mic)	Required for studio condenser mics; leave off for dynamic mics like an SM58 or PodMic.
Loopback: Mic 1 Send	0 dB	Sends your full, unattenuated voice level into the Loopback recording stream.
Loopback: Mic 2 Send	Off (-60)	Keeps unused preamp noise out of your recording.
Loopback: PC Audio	-12 dB to -18 dB	Drops background music, game audio, or call audio down so your voice stays clear and intelligible on top of it (use -6 dB if you want the PC audio nearly as loud as your voice).
Monitor Mix	100% (or 75% if you want to hear your own voice)	At 100%, your headphones only hear the PC audio cleanly without vocal echo; lower it toward 50% if you want zero-latency voice monitoring while speaking.
Main Volume	Comfortable headphone level	Only affects your ears—changing Main Volume does not make your recording louder or quieter.

1. Recommended Settings in Your EVO 4 GUIExport to Sheets

2. Settings in Your Recording App (Audacity, Ardour, OBS, etc.)

• Recording Input / Device: Select EVO 4 (Channels 3 & 4 / Loopback) as a Stereo track.
(Tip: In Audacity on Linux, select the pipewire or pulse host, choose EVO4, and set recording channels to 4 (or Channels 3–4)—if Audacity records all 4 channels at once, Tracks 1–2 will be your isolated dry mic and Tracks 3–4 will be your combined Mic + PC Loopback mix!)
• Software Monitoring / Input Monitoring: Turn this OFF in your recording app. Because PC Audio is active in the Loopback Mixer, monitoring Channels 3 & 4 through your speakers/headphones will cause an immediate audio echo or feedback loop.

3. Quick 10-Second Soundcheck

1. Play your PC audio (music, video, or call) at normal volume.
2. Speak into Mic 1 at your normal recording distance and hit Record for 10 seconds.
3. Play it back—if the PC audio is slightly too loud behind your voice, nudge the PC Audio slider down by 3–4 dB in your GUI and click Save Preset so you can recall this exact setup anytime.

Q: - But my MIC 1 gain only goes down to -8 dB

A: - That is completely normal—+20 dB to +45 dB is where you will actually set your Mic 1 Gain slider, while -12 dB to -6 dB is the target readout on your green level meter above it.

It is easy to mix up those two numbers because they are both measured in decibels (dB), so here is how they relate:
• Mic 1 Gain Slider (-8 dB to +50 dB): This is how much amplification the EVO 4's preamp adds to boost your microphone's tiny electrical signal.
	• For a condenser mic (+48V on), you will typically set the slider around +18 dB to +30 dB.
	• For a dynamic mic (+48V off, like an SM58), you will typically set the slider around +35 dB to +48 dB.
• Peak Level Meter (-60 dB to 0 dB): This is the resulting digital volume entering your computer (0 dB is the absolute ceiling before distortion/clipping).

How to Dial It In Quickly

1. Speak into your mic at your normal talking volume.
2. Turn Mic 1 Gain up (for example, start around +25 dB) while watching the Mic 1 peak meter bar at the top of the column.
3. Keep adjusting the Gain slider until your voice makes the meter bounce into the green/yellow zone (-12 dB to -6 dB) without hitting red (0 dB).

Q: - When I click the buttons for MIC 1 or 2 or the Main volume or loopback Mix they don't update on the hardware. Can we update the hardware to match and vice versa?

A: - Unfortunately, no—that is a physical hardware limitation of the Audient EVO 4 itself, not a bug in the Python code.

As confirmed in the audient-evo-py hardware reverse-engineering documentation (dev/DESIGN.md) as checked earlier:
"No HID interface. Front panel buttons/knob are internal to the device."
"No front panel USB access — The physical buttons (input1, input2, volume, mixer, 48V) and rotary encoder are handled by the device's [internal microcontroller]."

Why This Happens

• Internal-Only Selector Circuit: On the EVO 4 hardware, the physical 1, 2, Monitor Mix, and Volume buttons are wired exclusively to the internal microcontroller that decides what the single physical rotary dial controls. Audient never connected those four selector buttons—or their LEDs—to the USB control bus.
• Even Official Apps Can't Do It: Audient's own official Windows and macOS EVO Control software has the exact same limitation—clicking a channel strip in the official desktop app cannot remotely switch which button is lit up on the physical box, and pressing 1 or 2 on the box (without turning the dial) doesn't send any signal over USB to the computer.
• What Does Sync Both Ways: Only actual audio parameters (Gain, Main Volume, Monitor Mix, +48V Phantom, Input Mute, and Output Mute) travel over USB—which is why turning the dial on the hardware updates your GUI sliders, and toggling +48V or Mute in your GUI lights up the real LEDs on your EVO 4.

We've left the icons in the GUI for quick one-click focus for keyboard arrows and scroll wheel.
