import pygame
import sys
import numpy as np
import wave
import random

#initialize pygame
pygame.init()
pygame.mixer.init()

# 1. Set up the display window
WIDTH, HEIGHT = 800, 800
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Audio Visualizer - Stage 3 (Real-Time FFT)")

# Define colors
BACKGROUND_COLOR = (10, 10, 15)  
BAR_COLORS = [(0, 255, 200), (0, 200, 255), (255, 0, 200), (200, 0, 255), (255, 200, 0), (0, 255, 200), (0, 200, 255)]
FLASH_TARGET_COLOR = (100,30, 90)

# Beat detection state variables
flash_intensity = 0.0  # 0.0 = normal dark background, 1.0 = maximum flash color
FADE_SPEED = 0.08      # How fast the flash disappears per frame (lower = longer fade)
BEAT_THRESHOLD = 550   # Trigger flash if bass bars go higher than 550 pixels

# 2. Open the WAV file for processing and playback
TRACKPATH = 'song1.wav'

#start audio
pygame.mixer.music.load('song1.wav') 
pygame.mixer.music.play()

# Open the exact same file using Python's binary wave reader
wav_file = wave.open(TRACKPATH, 'rb')
sample_rate = wav_file.getframerate()
num_channels = wav_file.getnchannels()
raw_frames = wav_file.readframes(-1)
wav_file.close()

# Convert raw byte string instantly into a NumPy array of 16-bit integers
audio_data = np.frombuffer(raw_frames, dtype = np.int16)

# If stereo, slice the array to read the left channel only (keeps math simple)
if num_channels == 2:
    audio_data = audio_data[::2]

#game loop control
running = True

clock = pygame.time.Clock()
#------Main program loop-------
while running:
    clock.tick(60)
    #Handle Events (like clicking the 'X' to close the window)
    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    current_bg =(
        int(BACKGROUND_COLOR[0]+ (FLASH_TARGET_COLOR[0]-BACKGROUND_COLOR[0])* flash_intensity),
        int(BACKGROUND_COLOR[1]+ (FLASH_TARGET_COLOR[1]-BACKGROUND_COLOR[1])* flash_intensity),
        int(BACKGROUND_COLOR[2]+ (FLASH_TARGET_COLOR[2]-BACKGROUND_COLOR[2])* flash_intensity)
    )
    screen.fill(current_bg)

    # 3. FFT Real-Time Processing
    # Get current playback timestamp from the mixer (in milliseconds)
    pos_ms = pygame.mixer.music.get_pos()

    # Map the time millisecond to the exact sample index in our array
    current_sample = int(sample_rate* (pos_ms/1000))

    # Number of samples to read per frame (a power of 2 works best for Cooley-Tukey FFT)
    chunk_size = 2048

    # Fallback to static data if track ends or lags
    dummy_heights = [10, 10, 10, 10, 10]



    # Ensure the slice stays completely within the boundaries of the data array
    if 0 <= current_sample < (len(audio_data)- chunk_size):
        # Extract a tiny 2048-sample window of the audio
        audio_slice = audio_data[current_sample: current_sample + chunk_size]

        # Run the Fast Fourier Transform!
        fft_complex = np.fft.fft(audio_slice)

        # Take the absolute value to get the true magnitude of the frequencies
        # The second half of an FFT output is a mirror image, so we slice it in half
        magnitudes = np.abs(fft_complex[:chunk_size//2])

        # Split the frequencies evenly among our 7 visual bar
        bounds = [0, 6, 15, 32, 70, 150, 450, 1024]
        multipliers = [0.6, 0.8, 1.1, 2.0, 4.0, 7.0, 15.0]
        num_bars = 7
        samples_per_bar = len(magnitudes) // num_bars

        dynamic_heights = []


        for i in range(num_bars):
            start_idx = bounds[i]
            end_idx = bounds[i+1]

            # Find the average magnitude inside this frequency range
            if start_idx == end_idx:
                avg_magnitude = 0
            else:
                avg_magnitude = np.mean(magnitudes[start_idx:end_idx])

            # Give higher bars a smooth multiplier boost as we move right
            # Bar 0 gets 1.0x, Bar 5 gets ~5.0x, Bar 9 gets a 10.0x boost
            
            
            # Scale factor: Divides down the massive 16-bit magnitudes to fit your screen pixels
            # Feel free to change 150000 higher or lower to match your song's master volume!
            scaled_height = int(avg_magnitude * multipliers[i]/ 6000)

            # Keep heights clamped so they stay cleanly bounded on screen
            scaled_height = min(scaled_height, 800)
            scaled_height = max(scaled_height, 10)

            dynamic_heights.append(scaled_height)

            dummy_heights = dynamic_heights

            # --- BEAT DETECTION CHECK ---
            if dummy_heights[0] > BEAT_THRESHOLD:
                flash_intensity = 1.5

            # --- SMOOTH FADE DECAY ---
            # This runs every frame outside the audio conditional so the fade happens smoothly
        if flash_intensity > 0:
            flash_intensity -= FADE_SPEED
            if flash_intensity < 0:
              flash_intensity = 0.0
            

   # 4. Rendering the Active Bars
    bar_width = 75
    gap = 0
    start_x = 150


    for i, bar_height in enumerate(dummy_heights):
        x = start_x + i * (bar_width + gap)
        y = HEIGHT/2
        Xfactor = x +random.randint(0,5)
        pygame.draw.rect(screen, BAR_COLORS[i], (x, y, bar_width, bar_height)) 
        pygame.draw.rect(screen, BAR_COLORS[i], (x, y-bar_height, bar_width, bar_height))         

    # Flip the buffer canvas
    pygame.display.flip()

# Clean up and close
pygame.mixer.music.stop()
pygame.quit()
sys.exit()