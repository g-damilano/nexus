#requires -Version 5.1
param([Parameter(Mandatory=$true)][string]$Helper,
    [Parameter(Mandatory=$true)][string]$Fixture,
    [Parameter(Mandatory=$true)][string]$Root)
$ErrorActionPreference='Stop'
if(-not ([IO.Path]::GetFullPath($Root).StartsWith('G:\'))){throw 'g_fixture_root_required'}
if(Test-Path -LiteralPath $Root){throw 'fresh_fixture_root_required'}
[void](New-Item -ItemType Directory -Path $Root)
. $Helper
Initialize-NexusFirstAccess
Add-Type -Path $Fixture
# Inspect/freeze the EXACT installed production health body before any socket
# is opened. Only real-call observers replace expressions below, never policy.
$permit=[NexusFirstAccessV1.Operation]::FromUi(60000)
Install-NexusFirstAccessWorkerBoundary $permit
$health=${function:Test-NexusManagementHealth}.ToString()
$permit.Cancel();$permit.Finish();$permit.Dispose()
# Restore normal main-runspace functions; nested workers install their own.
. $Helper
$map=[ordered]@{
    "[Net.HttpWebRequest]::Create(`$Url+'/health')"="[NexusHealthFixture]::Create(`$Url+'/health')"
    '$request.GetResponse()'='[NexusHealthFixture]::Response($request)'
    '$stream.Read($bytes,$count,$bytes.Length-$count)'='[NexusHealthFixture]::Read($stream,$bytes,$count,($bytes.Length-$count))'
    '$request.Abort()'='[NexusHealthFixture]::Abort($request)'
    '$response.Dispose()'='[NexusHealthFixture]::CloseResponse($response)'
}
$observed=$health
foreach($item in $map.GetEnumerator()){
    if(($observed.Split(@($item.Key),[StringSplitOptions]::None)).Count -ne 2){throw 'health_observer_expression_not_unique'}
    $observed=$observed.Replace($item.Key,$item.Value)
}
$healthBytes=[Text.Encoding]::UTF8.GetBytes($health)
$sha=[Security.Cryptography.SHA256]::Create()
try{$healthHash=([BitConverter]::ToString($sha.ComputeHash($healthBytes))).Replace('-','').ToLowerInvariant()}
finally{$sha.Dispose();[Array]::Clear($healthBytes,0,$healthBytes.Length)}
$factory=${function:Start-NexusFirstAccessWorker}.ToString()
$marker=' Install-NexusFirstAccessWorkerBoundary $Operation'
if(-not $factory.Contains($marker)){throw 'worker_boundary_missing'}
# Test-local authority is a fixture URL derived only from our already-bound
# exclusive numeric listener. Real GetBoot and health remain in the worker.
$setup=@'

function global:Invoke-NexusDocker {throw 'fixture_docker_forbidden'}
function Get-NexusFirstAccessAuthority {
 param($Path)
 if($Path -cne 'owned-http-fixture'){throw 'fixture_authority_rejected'}
 return [pscustomobject]@{data=@{url=[NexusHealthFixture]::Current.Url;container_id=('a'*64);nonce=('b'*32)}}
}
function Get-NexusOwnedObservation {
 param($Authority)
 if($Authority.data.url -cne [NexusHealthFixture]::Current.Url){throw 'fixture_url_rejected'}
 return [pscustomobject]@{Id=('a'*64);RestartCount=0;State=[pscustomobject]@{
  Running=$true;Pid=123;StartedAt='2026-12-03T00:00:00.000000000Z'}}
}
function Read-NexusFirstAccessPrivate {
 param($Authority)
 [NexusHealthFixture]::Current.PrivateReads++
 throw 'fixture_private_read_forbidden'
}
function global:Test-NexusManagementHealth {
OBSERVED_HEALTH_BODY
}
'@
$setup=$setup.Replace('OBSERVED_HEALTH_BODY',$observed)
$script:HttpFactory=[scriptblock]::Create($factory.Replace($marker,$marker+$setup))
$script:HttpCapture=[pscustomobject]@{Job=$null;Browser=0}
function Start-NexusFirstAccessWorker {
    param($Path,$Action,$Milliseconds=60000)
    $script:HttpCapture.Job=& $script:HttpFactory $Path $Action $Milliseconds
    return $script:HttpCapture.Job
}
function Open-NexusCandidateBrowser {param($Url) $script:HttpCapture.Browser++;throw 'fixture_browser_forbidden'}
$records=New-Object Collections.Generic.List[object]
$server=$null
try{
    # One in-process test server, exclusively127.0.0.1:OS-unused-port; never
    # wildcard/Docker/old lab. No offline-guard permission or proxy changes.
    $server=New-Object NexusHealthFixture
    foreach($case in @('valid_health','http_503','redirect','oversize','malformed_body','proxy_refusal',
        'header_stall','body_stall','header_cancel','body_cancel','header_deadline','body_deadline')){
        $server.Reset($case);$script:HttpCapture.Job=$null
        $capture=$script:HttpCapture
        $job=$null;$code=$null;$clean=$false
        $state=[pscustomobject]@{Phase=0;Form=$null;Box=$null;Failure=$null;AwaitProved=$false
            CancelWatch=$null;CancelDeliveryMs=$null;PendingAtCancel=$false;CloseWatch=$null}
        $clock=[Diagnostics.Stopwatch]::StartNew()
        try{
            if($case -in @('header_cancel','body_cancel')){
                $cancel=New-Object Windows.Forms.Timer
                $cancel.Interval=if($case -eq 'body_cancel'){10}else{100}
                $cancel.Add_Tick({
                    $cancel.Stop()
                    $state.CancelDeliveryMs=$state.CancelWatch.ElapsedMilliseconds
                    $state.PendingAtCancel=(-not $capture.Job.Async.IsCompleted)
                    $state.CloseWatch=[Diagnostics.Stopwatch]::StartNew()
                    $state.Form.CancelButton.PerformClick()
                }.GetNewClosure())
                $driver=New-Object Windows.Forms.Timer;$driver.Interval=10
                $driver.Add_Tick({
                    try{
                        $form=@([Windows.Forms.Application]::OpenForms|Where-Object {$_.Text -eq 'Nexus - protected first access'})[0]
                        if(-not $form){return}
                        $state.Form=$form
                        $controls=@($form.Controls[0].Controls)
                        $state.Box=@($controls|Where-Object {$_ -is [NexusFirstAccessV1.CodeBox]})[0]
                        $buttons=@($controls|Where-Object {$_ -is [Windows.Forms.Button]})
                        if($state.Phase -eq 0){
                            if($state.Box.Text.Length -ne 0){throw 'fixture_initial_value'}
                            $buttons[0].PerformClick();$state.Phase=1;return
                        }
                        $await=if($case -eq 'header_cancel'){
                            $server.Phase -eq 'header_wait' -and $server.RequestCalls -eq 1
                        }else{$server.Phase -eq 'body_wait' -and $server.ReadWaiting -eq 1}
                        if($state.Phase -eq 1 -and $await){
                            if($capture.Job.Async.IsCompleted){throw 'cancel_phase_already_completed'}
                            $state.AwaitProved=$true;$state.CancelWatch=[Diagnostics.Stopwatch]::StartNew()
                            $cancel.Start();$state.Phase=2
                        }
                    }catch{
                        $state.Failure='fixture_ui_phase_unverified'
                        $driver.Stop();if($state.Form){$state.Form.Close()}
                    }
                }.GetNewClosure())
                $driver.Start()
                try{Show-NexusFirstAccess 'owned-http-fixture'}
                finally{$driver.Stop();$driver.Dispose();$cancel.Stop();$cancel.Dispose()}
                $job=$capture.Job;$code=$job.Operation.Code;$clean=$job.Operation.CleanupConfirmed
                if($state.Failure -or -not $state.AwaitProved -or -not $state.PendingAtCancel -or
                    $state.CancelDeliveryMs -ge 500 -or -not $state.Form.IsDisposed -or
                    $state.Box.Text.Length -ne 0 -or -not $state.Box.UseSystemPasswordChar){
                    throw 'actual_http_cancel_ui_or_phase_failed'
                }
            }else{
                $action=if($case -in @('valid_health','proxy_refusal')){'Browser'}else{'Read'}
                $deadline=if($case -like '*deadline'){500}else{60000}
                $job=Start-NexusFirstAccessWorker 'owned-http-fixture' $action $deadline
                if(-not $job.Async.AsyncWaitHandle.WaitOne(5000)){throw 'health_pipeline_not_bounded'}
                $code=$job.Operation.Code
                foreach($stream in @($job.PowerShell.Streams.Error,$job.PowerShell.Streams.Warning,
                    $job.PowerShell.Streams.Verbose,$job.PowerShell.Streams.Debug,$job.PowerShell.Streams.Information)){
                    foreach($item in $stream){if($item.ToString().Contains([NexusHealthFixture]::Canary)){throw 'fixture_body_escaped_worker_stream'}}
                }
                $clean=Close-NexusFirstAccessWorker $job
            }
            if(-not $server.Drain(5000)){throw 'fixture_peer_not_drained'}
            $positive=($case -in @('valid_health','proxy_refusal'))
            $expectedRequests=if($positive){3}else{1}
            if(-not $clean -or -not $job.Async.IsCompleted -or $job.Operation.ActiveChildren -ne 0 -or
                $job.Operation.HasPrivateResult -or $server.PrivateReads -ne 0 -or
                $server.Requests -ne $expectedRequests -or $server.PeerClosed -ne $server.Requests -or
                $server.AbortCalls -ne $server.Requests -or $server.ProxyRequests -ne 0 -or
                $server.RedirectTargets -ne 0 -or $server.ProxyNullAtSend -ne $server.Requests){
                throw 'health_transport_or_disposal_unverified'
            }
            if($positive -and $code -cne 'browser_verified'){throw 'valid_health_rejected'}
            if(-not $positive -and $code -notin @('first_access_unavailable','operation_cancelled')){
                throw 'health_failure_not_fixed'
            }
            if($case -like '*deadline' -and ($server.Phase -notin @('header_wait','body_wait') -or
                $code -cne 'operation_cancelled')){throw 'deadline_did_not_cover_actual_http_phase'}
            if($case -eq 'proxy_refusal' -and $server.ProxySeeded -ne 3){throw 'local_request_proxy_not_seeded'}
            $records.Add([pscustomobject]@{case=$case;pass=$true;fixed_code=$code
                actual_requests=$server.Requests;actual_abort_calls=$server.AbortCalls
                actual_response_dispose_calls=$server.DisposeCalls;peer_closed=$server.PeerClosed
                numeric_direct_requests=$server.ProxyNullAtSend;proxy_requests=$server.ProxyRequests
                redirect_targets=$server.RedirectTargets;private_reads=$server.PrivateReads
                awaited_phase_before_cancel=$state.AwaitProved;worker_pending_at_cancel=$state.PendingAtCancel
                cancel_delivery_ms=$state.CancelDeliveryMs
                close_and_join_ms=if($state.CloseWatch){$state.CloseWatch.ElapsedMilliseconds}else{$null}
                elapsed_seconds=[Math]::Round($clock.Elapsed.TotalSeconds,3);cleanup_confirmed=$clean})
        }catch{
            # First failure retained as HOLD, no retry/changed timeout/oracle.
            $records.Add([pscustomobject]@{case=$case;pass=$false;code='http_fixture_case_unverified'
                requests=$server.Requests;peer_closed=$server.PeerClosed;phase=$server.Phase
                request_calls=$server.RequestCalls;read_calls=$server.ReadCalls;private_reads=$server.PrivateReads
                abort_calls=$server.AbortCalls;dispose_calls=$server.DisposeCalls
                elapsed_seconds=[Math]::Round($clock.Elapsed.TotalSeconds,3)})
            if($job){[void](Close-NexusFirstAccessWorker $job)}
            break
        }
    }
}finally{if($server){$server.Dispose()}}
$pass=($records.Count -eq 12 -and @($records|Where-Object {-not $_.pass}).Count -eq 0)
$record=[pscustomobject]@{outcome=if($pass){'PASS_SCOPED'}else{'HOLD_FIRST_FAILURE'}
    cases_executed=$records.Count;results=$records.ToArray();production_health_body_sha256=$healthHash
    fixture_url=if($server){$server.Url}else{$null};server_disposed=$true
    actual_docker_token_login_browser_clipboard_calls=0;global_proxy_or_guard_changes=0
    observer_expressions=5;scope='Real production health body/real HttpWebRequest/stream/Abort/Dispose; test-local exact authority/boot and numeric owned server only'}
$record|ConvertTo-Json -Depth 10|Set-Content -LiteralPath (Join-Path $Root 'result.json')
$record|ConvertTo-Json -Depth 10
if(-not $pass){exit 1}
