import Foundation

// Keep remote material out of AVAssetReader. Reject redirects, HTML and oversized media.
final class Transfer: NSObject, URLSessionDataDelegate, @unchecked Sendable {
    private let limit=512*1024*1024
    private let file:FileHandle
    private var bytes=0
    private var success=false
    private let done=DispatchSemaphore(value:0)
    init(_ file:FileHandle){self.file=file}
    func urlSession(_ session:URLSession,task:URLSessionTask,willPerformHTTPRedirection response:HTTPURLResponse,
                    newRequest request:URLRequest,completionHandler:@escaping (URLRequest?)->Void){completionHandler(nil)}
    func urlSession(_ session:URLSession,dataTask:URLSessionDataTask,didReceive response:URLResponse,
                    completionHandler:@escaping (URLSession.ResponseDisposition)->Void){
        let mime=response.mimeType ?? ""
        let valid=(response as? HTTPURLResponse)?.statusCode==200 && response.expectedContentLength<=Int64(limit)
        completionHandler(valid && (mime.hasPrefix("video/") || mime=="application/octet-stream") ? .allow : .cancel)
    }
    func urlSession(_ session:URLSession,dataTask:URLSessionDataTask,didReceive data:Data){
        bytes+=data.count
        guard bytes<=limit else {dataTask.cancel();return}
        do {try file.write(contentsOf:data)} catch {dataTask.cancel()}
    }
    func urlSession(_ session:URLSession,task:URLSessionTask,didCompleteWithError error:Error?){
        success=error==nil && bytes>0 && bytes<=limit
        done.signal()
    }
    func read(_ u:URL)throws {
        let cfg=URLSessionConfiguration.ephemeral
        cfg.urlCache=nil;cfg.httpCookieStorage=nil;cfg.urlCredentialStorage=nil
        cfg.timeoutIntervalForResource=600
        let session=URLSession(configuration:cfg,delegate:self,delegateQueue:nil)
        session.dataTask(with:u).resume()
        done.wait()
        session.finishTasksAndInvalidate()
        if !success {throw Problem("Direct video required: no login, redirects or files over 512 MiB. Use a local file instead.")}
    }
}
func localCopy(_ input:URL,_ dir:URL)throws -> URL {
    if input.isFileURL {return input}
    let fm=FileManager.default
    try fm.createDirectory(at:dir,withIntermediateDirectories:false,attributes:[.posixPermissions:0o700])
    let path=dir.appendingPathComponent("input."+input.pathExtension)
    guard fm.createFile(atPath:path.path,contents:nil) else {throw Problem("Cannot create temporary file")}
    let file=try FileHandle(forWritingTo:path)
    defer {try? file.close()}
    try Transfer(file).read(input)
    return path
}
