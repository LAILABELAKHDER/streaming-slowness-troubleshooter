import os

import subprocess



# Configuration

input_video = "ligaMatch.mp4"  # Chemin vers votre vidéo source

output_dir = "Encoded-Videos"        # Dossier de sortie pour les fichiers DASH

codecs = ["h264"]         # Liste des codecs à utiliser

scale_options = [

    (320, 240),

    (384, 288),

    (512, 384),

    (640, 480),

    (1280, 720),

    (1920, 1080),

    (3840, 2160)

]



# Créer le dossier de sortie s'il n'existe pas

os.makedirs(output_dir, exist_ok=True)



# Encodage pour chaque codec et résolution

encoded_files = []

for codec in codecs:

    print(f"Encoding with {codec}...")

    for i, resolution in enumerate(scale_options):

        width, height = resolution

        output_file = f"{output_dir}/{codec}_{i}_video1.mp4"

        

        if codec == "h264":

            command = [

                "ffmpeg",

                "-i", input_video,

                "-vf", f"scale={width}:{height}",

                "-c:v", "libx264",

                "-preset", "slow",

                "-crf", "18",

                "-movflags", "+faststart",

                "-r", "25",

                "-x264-params", "keyint=50:min-keyint=50:scenecut=0",

                "-an",



                output_file

            ]

        # Exécuter la commande FFmpeg

        subprocess.run(command, check=True)

        encoded_files.append(output_file)



print("Encodage terminé. Fichiers générés:")

for f in encoded_files:

    print(f)



os.makedirs("dash", exist_ok=True)


# Fonction pour générer le manifeste DASH avec MP4Box

def generate_mpd(output_dir, encoded_files):

    # Ici nous construisons la commande MP4Box avec des fichiers vidéo h264 générés.

    # Vous pouvez adapter les identifiants (après "id=") selon les résolutions réelles.

    command = [

       "MP4Box",

        "-dash", "4000",

        "-frag", "4000",

        "-rap",

        "-segment-name", "segment_$RepresentationID$_",

        "-fps", "25",
        f"{output_dir}/h264_0_video1.mp4#video:id=240p",
        
        f"{output_dir}/h264_1_video1.mp4#video:id=288p",

        f"{output_dir}/h264_2_video1.mp4#video:id=384p",

        f"{output_dir}/h264_3_video1.mp4#video:id=480p",

        f"{output_dir}/h264_4_video1.mp4#video:id=720p",

        f"{output_dir}/h264_5_video1.mp4#video:id=1080p",

        f"{output_dir}/h264_6_video1.mp4#video:id=2160p",

        "-out", "dash/playlist.mpd"

    ]

    subprocess.run(command, check=True)



# Générer le fichier MPD unique

generate_mpd(output_dir, encoded_files)



print("Encoding and MPD generation completed!")
