from pathlib import Path
import tempfile
import unittest


def plan(blender, scene, output, frame):
    scene=Path(scene).resolve(strict=True)
    output=Path(output).resolve(strict=True)
    blender=Path(blender).resolve(strict=True)
    if not blender.is_file() or not scene.is_file() or scene.suffix.lower()!=".blend":
        raise ValueError("invalid executable or scene")
    if not output.is_dir() or output==scene.parent or any(output.iterdir()):
        raise ValueError("dedicated empty output directory required")
    if type(frame) is not int or not 1<=frame<=100000:
        raise ValueError("invalid frame")
    return [str(blender),"--background","--disable-autoexec",str(scene),
            "-E","CYCLES","-o",str(output/"frame_####"),"-F","PNG",
            "-f",str(frame),"--","--cycles-device","CPU"]


class BlenderPlanTests(unittest.TestCase):
    def test_command_and_isolation(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            exe=root/"blender"
            exe.touch()
            scene=root/"scene.blend"
            scene.write_bytes(b"fixture")
            output=root/"renders"
            output.mkdir()
            args=plan(exe,scene,output,1)
            self.assertEqual(args[0],str(exe))
            self.assertLess(args.index("--disable-autoexec"),args.index(str(scene)))
            self.assertEqual(args[-2:],["--cycles-device","CPU"])
            self.assertEqual(args[args.index("-o")+1],str(output/"frame_####"))
            self.assertEqual(scene.read_bytes(),b"fixture")

    def test_invalid_output_and_frame(self):
        with tempfile.TemporaryDirectory() as root:
            root=Path(root)
            exe=root/"blender"
            exe.touch()
            scene=root/"scene.blend"
            scene.touch()
            output=root/"renders"
            output.mkdir()
            with self.assertRaises(ValueError):
                plan(exe,scene,root,1)
            with self.assertRaises(ValueError):
                plan(exe,scene,output,True)
            (output/"existing.png").touch()
            with self.assertRaises(ValueError):
                plan(exe,scene,output,1)
