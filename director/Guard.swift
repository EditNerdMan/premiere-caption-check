import AVFoundation
import Vision
import Foundation

struct Sample: Codable {
    let t: Double
    let faces, text: [[Double]]
}
func boxes(_ observations: [VNDetectedObjectObservation]) -> [[Double]] {
    observations.map { o in
        let b = o.boundingBox
        return [Double(b.minX),Double(1-b.maxY),Double(b.width),Double(b.height)]
    }
}
let args = CommandLine.arguments
let asset = AVURLAsset(url: URL(fileURLWithPath: args[1]))
let reader = AVAssetImageGenerator(asset: asset)
reader.appliesPreferredTrackTransform = true
reader.maximumSize = CGSize(width: 960, height: 960)
reader.requestedTimeToleranceBefore = .zero
reader.requestedTimeToleranceAfter = CMTime(seconds:0.05,preferredTimescale:600)
var results = [Sample]()
for t in stride(from:0.0,to:asset.duration.seconds,by: args.count > 3 ? 1.0 : 0.4) {
    autoreleasepool {
        do {
            let image = try reader.copyCGImage(at: CMTime(seconds:t,preferredTimescale:600), actualTime:nil)
            let face = VNDetectFaceRectanglesRequest()
            let text = VNRecognizeTextRequest()
            text.recognitionLevel = .accurate
            text.recognitionLanguages = ["ko-KR","en-US"]
            text.usesLanguageCorrection = false
            try VNImageRequestHandler(cgImage:image).perform(args.count > 3 ? [face] : [face,text])
            results.append(Sample(t:t,faces:boxes(face.results ?? []),text:boxes(text.results ?? [])))
        } catch {
            fputs("Vision sample unavailable\n",stderr)
        }
    }
}
try JSONEncoder().encode(results).write(to: URL(fileURLWithPath:args[2]),options:.atomic)
